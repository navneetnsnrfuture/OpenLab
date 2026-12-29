/** Local lossless JSON formatting and JWT decode-only helpers. No evaluation, I/O or token verification. */
const MAX_JSON=128*1024, MAX_JWT=16*1024, MAX_OUTPUT=512*1024;
const MAX_NODES=50000, MAX_DEPTH=64;
const encoder=new TextEncoder();

function bounded(value,max,label) {
  if(typeof value!=="string"||value.length>max||encoder.encode(value).length>max) throw new Error(label+" exceeds the allowed size.");
}
function invalidJson() { throw new Error("Invalid JSON. Nothing was executed."); }
function jsonLimit() { throw new Error("JSON nesting or item count exceeds formatter capacity."); }
function encodedString(value) {
  // Render JSON strings as data, not HTML. Escaping preserves the decoded value.
  return JSON.stringify(value).replace(/[<>&\u2028\u2029]/g,c=>"\\u"+c.charCodeAt(0).toString(16).padStart(4,"0"));
}
function validUnicode(value) {
  for(let i=0;i<value.length;i++){
    const code=value.charCodeAt(i);
    if(code>=0xd800&&code<=0xdbff){
      const next=value.charCodeAt(++i);
      if(!(next>=0xdc00&&next<=0xdfff)) invalidJson();
    }else if(code>=0xdc00&&code<=0xdfff) invalidJson();
  }
}

/**
 * A bounded recursive descent over JSON only. Unlike JSON.parse + stringify
 * of arbitrary objects, number lexemes are never coerced to JS Number and
 * duplicate decoded keys are rejected. Attacker-controlled JSON never
 * becomes an object with data properties (including prototype keys).
 */
function parseJson(text) {
  let i=0,nodes=0;
  const numberPattern=/-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?/y;
  const ws=()=>{while(i<text.length&&" \t\r\n".includes(text[i]))i++;};
  function readString(){
    if(text[i]!=='"')invalidJson();
    const start=i++;
    while(i<text.length){
      const char=text[i++];
      if(char==='"'){
        let value;try{value=JSON.parse(text.slice(start,i));}catch{invalidJson();}
        validUnicode(value);
        return {value,encoded:encodedString(value)};
      }
      if(char==="\\"){
        const escape=text[i++];
        if(escape==="u"){
          if(!/^[0-9a-fA-F]{4}$/.test(text.slice(i,i+4)))invalidJson();
          i+=4;
        }else if(escape===undefined||!'"\\/bfnrt'.includes(escape))invalidJson();
      }else if(char.charCodeAt(0)<32)invalidJson();
    }
    invalidJson();
  }
  function readValue(depth){
    if(++nodes>MAX_NODES||depth>MAX_DEPTH)jsonLimit();
    ws();
    const c=text[i];
    if(c==="{"){
      i++;ws();
      const entries=[],keys=new Set();
      if(text[i]==="}"){i++;return {type:"object",entries};}
      while(i<text.length){
        ws();
        const key=readString();
        if(keys.has(key.value))throw new Error("Duplicate JSON object key rejected. Nothing was changed.");
        keys.add(key.value);ws();
        if(text[i++]!==":")invalidJson();
        entries.push([key.encoded,readValue(depth+1)]);ws();
        const delim=text[i++];
        if(delim==="}")return {type:"object",entries};
        if(delim!==",")invalidJson();
      }
      invalidJson();
    }
    if(c==="["){
      i++;ws();
      const entries=[];
      if(text[i]==="]"){i++;return {type:"array",entries};}
      while(i<text.length){
        entries.push(readValue(depth+1));ws();
        const delim=text[i++];
        if(delim==="]")return {type:"array",entries};
        if(delim!==",")invalidJson();
      }
      invalidJson();
    }
    if(c==='"')return {type:"string",raw:readString().encoded};
    for(const [literal,type] of [["true","boolean"],["false","boolean"],["null","null"]]){
      if(text.startsWith(literal,i)){i+=literal.length;return {type,raw:literal};}
    }
    if(c==="-"||(c!==undefined&&/[0-9]/.test(c))){
      numberPattern.lastIndex=i;
      const match=numberPattern.exec(text);
      if(!match)invalidJson();
      i=numberPattern.lastIndex;
      return {type:"number",raw:match[0]};
    }
    invalidJson();
  }
  const result=readValue(0);ws();
  if(i!==text.length)invalidJson();
  return result;
}
function renderJson(root,indent) {
  const pieces=[];let size=0;
  function append(piece){
    size+=piece.length;
    if(size>MAX_OUTPUT)throw new Error("Formatted JSON exceeds output capacity.");
    pieces.push(piece);
  }
  function line(depth){if(indent)append("\n"+" ".repeat(depth*indent));}
  function render(node,depth){
    if(node.type!=="object"&&node.type!=="array"){append(node.raw);return;}
    const object=node.type==="object";
    append(object?"{":"[");
    node.entries.forEach((entry,index)=>{
      if(index)append(",");
      line(depth+1);
      if(object){append(entry[0]);append(indent?": ":":");render(entry[1],depth+1);}
      else render(entry,depth+1);
    });
    if(node.entries.length)line(depth);
    append(object?"}":"]");
  }
  render(root,0);
  const result=pieces.join("");
  if(encoder.encode(result).length>MAX_OUTPUT)throw new Error("Formatted JSON exceeds output capacity.");
  return result;
}

/** Validate duplicate keys/structure before conversion. For manifest metadata only;
 * callers must separately validate numeric precision and fields. */
export function parseValidatedJson(text,maxBytes=128*1024){
  if(!Number.isInteger(maxBytes)||maxBytes<1||maxBytes>512*1024)throw Error("Invalid JSON input capacity.");
  bounded(text,maxBytes,"JSON input");
  if(!text.trim())throw Error("Enter JSON text.");
  parseJson(text);
  return JSON.parse(text);
}

/** Strict safe canonical integer-only JSON for metadata/aggregate reports. */
export function parseStrictIntegerJson(text,maxBytes=128*1024){
  if(!Number.isInteger(maxBytes)||maxBytes<1||maxBytes>512*1024)throw Error("Invalid JSON input capacity.");
  bounded(text,maxBytes,"JSON input");
  if(!text.trim())throw Error("Enter JSON text.");
  const root=parseJson(text);
  function check(node){
    if(node.type==="number"){
      if(node.raw.length>17||! /^(?:0|-?[1-9]\d*)$/.test(node.raw))throw Error("Metadata requires canonical integers, no fractional or exponent values.");
      const n=BigInt(node.raw);if(n<BigInt(Number.MIN_SAFE_INTEGER)||n>BigInt(Number.MAX_SAFE_INTEGER))throw Error("Metadata integer exceeds exact safe range.");
    }else if(node.type==="object")node.entries.forEach(([,value])=>check(value));
    else if(node.type==="array")node.entries.forEach(check);
  }
  check(root);return JSON.parse(text);
}

export function formatJson(text,indent=2) {
  bounded(text,MAX_JSON,"JSON input");
  if(indent!==2&&indent!==4)throw new Error("Use either two or four indentation spaces.");
  if(!text.trim())throw new Error("Enter JSON text.");
  const root=parseJson(text);
  return {
    kind:"json_format",top_level_type:root.type,
    formatted:renderJson(root,indent),compact:renderJson(root,0),
    assumptions:[
      "Local JSON formatting only; no evaluation, schema validation, network or storage.",
      "Numeric lexemes, including large integers and exponent notation, are preserved exactly. Duplicate decoded object keys and invalid Unicode are rejected.",
      "Render output as text, not HTML or executable code."
    ]
  };
}

function base64url(text,allowEmpty,label){
  if((!allowEmpty&&!text)||text.length>MAX_JWT||!/^[A-Za-z0-9_-]*$/.test(text)||text.length%4===1){
    throw new Error("Invalid "+label+" base64url segment.");
  }
  if(!text)return new Uint8Array(0);
  try{
    const normalized=text.replace(/-/g,"+").replace(/_/g,"/").padEnd(Math.ceil(text.length/4)*4,"=");
    const bytes=Uint8Array.from(atob(normalized),c=>c.charCodeAt(0));
    const exact=btoa(String.fromCharCode(...bytes)).replace(/=+$/,"").replace(/\+/g,"-").replace(/\//g,"_");
    if(exact!==text)throw new Error();
    return bytes;
  }catch{throw new Error("Invalid "+label+" base64url segment.");}
}
function jwtObject(segment,label){
  const bytes=base64url(segment,false,label);
  try{
    const decoded=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(bytes);
    const root=parseJson(decoded);
    if(root.type!=="object")throw new Error();
    return renderJson(root,2);
  }catch{throw new Error("Invalid "+label+" JSON object or encoding.");}
}

export function decodeJwt(text) {
  bounded(text,MAX_JWT,"JWT input");
  const parts=text.trim().split(".");
  if(parts.length!==3||!parts[0]||!parts[1])throw new Error("Use a synthetic three-segment JWT.");
  const header=jwtObject(parts[0],"header");
  const payload=jwtObject(parts[1],"payload");
  // Validate compact encoding only; do not return/verify or retain signature bytes.
  base64url(parts[2],true,"signature");
  const notice="Decoded only. Signature, integrity, expiration, issuer, audience and claims were not verified. Never use this result for authorization.";
  return {
    kind:"jwt_decode_only",header,payload,signature_present:parts[2]!=="",notice,
    limitations:[notice,"Use synthetic/test data only; token and claims are processed locally and never transmitted.",
      "Header/payload are exact formatted JSON strings, not trusted claims or executable objects. No raw token or signature is returned."]
  };
}
