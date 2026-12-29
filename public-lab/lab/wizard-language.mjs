// Scoped language assistance: wizard labels/help only. No private data, no translation API.
const english={
 "wizard-title":"Build My Project","wizard-intro":"Choose a product, describe the workload, select a region and budget. Enter your own rates from official pricing sources for an exact, transparent estimate. Unknown values remain unknown.",
 "wizard-heading1":"What do you want to build?","wizard-heading2":"Tell us about your project","wizard-heading3":"Your planning checklist",
 "wizard-workload-help":"Users are context only, never a capacity estimate. Enter measured or explicitly assumed workload totals. Blank means unknown; use 0 only when the resource truly is not used.",
 "wizard-budget-help":"A zero budget does not guarantee a free provider. Use explicit zero rates only when verified against official eligibility, quotas, region and expiry. Unknown rates stay unknown.",
 "wizard-next1":"Next: workload →","wizard-back2":"← Back","wizard-next2":"Next: deployment options →","wizard-back3":"← Edit workload","wizard-calc":"Compare entered rates","wizard-reset":"Reset wizard",
 "wizard-compare-title":"Compare candidate deployment rates","wizard-compare-help":"Find current prices for the exact service and region from official links. Enter your measured or assumed usage and manually checked rates. Costs exclude taxes, discounts, unentered features, committed plans, minimums and regional differences. No free allowance assumed, no currency conversion, no recommendation of capacity from user count.",
 "wizard-final-help":"This is a transparent planning comparison only. Free tiers/credits are subject to current provider eligibility, metering, region, expiry and account conditions. Verify official terms, set budgets and alerts before any approved deployment. The public wizard never creates resources or accounts.",
 "wizard-language-scope":"Primary wizard labels and help only; technical/provider content, validation details, and calculations remain English."
};
const hindi={
 "wizard-title":"अपना प्रोजेक्ट बनाएं","wizard-intro":"प्रोडक्ट चुनें, काम का अनुमान बताएं, क्षेत्र और बजट चुनें। सटीक अनुमान के लिए आधिकारिक स्रोतों से खुद जांची दरें दर्ज करें। अज्ञात मान अज्ञात ही रहेंगे।",
 "wizard-heading1":"आप क्या बनाना चाहते हैं?","wizard-heading2":"अपने प्रोजेक्ट की जानकारी दें","wizard-heading3":"आपकी योजना की चेकलिस्ट",
 "wizard-workload-help":"यूज़र्स की संख्या सिर्फ जानकारी है, क्षमता का अनुमान नहीं। मापा हुआ या स्पष्ट रूप से अनुमानित मासिक उपयोग दर्ज करें। खाली का मतलब अज्ञात है; 0 तभी दें जब संसाधन सचमुच उपयोग नहीं होगा।",
 "wizard-budget-help":"शून्य बजट का मतलब मुफ्त क्लाउड की गारंटी नहीं है। आधिकारिक पात्रता, सीमा, क्षेत्र और समाप्ति जांचकर ही शून्य दर दर्ज करें। अज्ञात दरों को अज्ञात ही रखें।",
 "wizard-next1":"आगे: उपयोग की जानकारी →","wizard-back2":"← वापस","wizard-next2":"आगे: डिप्लॉयमेंट विकल्प →","wizard-back3":"← उपयोग बदलें","wizard-calc":"दर्ज दरों की तुलना करें","wizard-reset":"विज़ार्ड रीसेट करें",
 "wizard-compare-title":"डिप्लॉयमेंट विकल्पों की दरें तुलना करें","wizard-compare-help":"आधिकारिक लिंक से चुनी सेवा और क्षेत्र की मौजूदा दर जांचें। अपना मासिक उपयोग और जांची दरें दर्ज करें। कर, छूट, अतिरिक्त फीचर, न्यूनतम शुल्क और क्षेत्रीय अंतर शामिल नहीं हैं। मुफ्त उपयोग, मुद्रा बदलाव या यूज़र संख्या से क्षमता नहीं मानते।",
 "wizard-final-help":"यह सिर्फ योजना बनाने की तुलना है। मुफ्त टियर और क्रेडिट की पात्रता, उपयोग सीमा, क्षेत्र, अवधि और खाते की शर्तें बदल सकती हैं। किसी स्वीकृत डिप्लॉयमेंट से पहले आधिकारिक शर्तें और बजट अलर्ट जांचें। यह विज़ार्ड कोई संसाधन या खाता नहीं बनाता।",
 "wizard-language-scope":"केवल मुख्य विज़ार्ड के लेबल और सहायता हिंदी में हैं। तकनीकी/प्रदाता जानकारी, जांच के विवरण और गणना अंग्रेज़ी में हैं।"
};
const hinglish={
 "wizard-title":"Apna project banayein","wizard-intro":"Product select karein, workload batayein, region aur budget choose karein. Official source se khud check ki hui rates enter karein. Unknown values unknown hi rahengi.",
 "wizard-heading1":"Aap kya banana chahte hain?","wizard-heading2":"Apne project ki details dein","wizard-heading3":"Aapki planning checklist",
 "wizard-workload-help":"Users count sirf context hai, capacity estimate nahi. Measured ya clearly assumed monthly usage enter karein. Blank ka matlab unknown; 0 sirf jab resource use nahi hoga.",
 "wizard-budget-help":"Zero budget ka matlab free cloud guarantee nahi. Official eligibility, quota, region aur expiry check karke hi zero rate enter karein. Unknown rates ko unknown rakhein.",
 "wizard-next1":"Next: workload details →","wizard-back2":"← Wapas","wizard-next2":"Next: deployment options →","wizard-back3":"← Workload edit","wizard-calc":"Entered rates compare karein","wizard-reset":"Wizard reset karein",
 "wizard-compare-title":"Deployment candidates ki rates compare karein","wizard-compare-help":"Official source se exact service aur region ki current rates verify karein. Apna measured/assumed usage aur checked rates enter karein. Tax, discount, extra features, minimums aur region differences included nahi. Free quota assume nahi, currency convert nahi, users count se capacity estimate nahi.",
 "wizard-final-help":"Yeh sirf planning comparison hai. Free tier/credits eligibility, usage limit, region, expiry aur account terms par depend karte hain. Approved deployment se pehle official terms aur budget alerts check karein. Wizard koi resource ya account create nahi karta.",
 "wizard-language-scope":"Sirf primary wizard labels/help Hinglish mein hain. Technical/provider details, validation aur calculations English mein hi hain."
};
const labels={
 en:{"wizard-users":"Monthly active users (context)","wizard-runtime":"Total monthly compute instance-hours","wizard-requests":"Monthly requests (total count)","wizard-storage":"Average storage GB-month","wizard-transfer":"Outbound data transfer GB/month","wizard-region":"Deployment region or locality","wizard-currency":"Comparison currency","wizard-budget":"Monthly budget (optional, same currency)","wizard-provenance":"Workload provenance"},
 hi:{"wizard-users":"मासिक सक्रिय यूज़र्स (सिर्फ संदर्भ)","wizard-runtime":"कुल मासिक कंप्यूट इंस्टेंस-घंटे","wizard-requests":"मासिक रिक्वेस्ट (कुल संख्या)","wizard-storage":"औसत स्टोरेज GB-माह","wizard-transfer":"बाहर भेजा गया डेटा GB/माह","wizard-region":"डिप्लॉयमेंट क्षेत्र या स्थान","wizard-currency":"तुलना की मुद्रा","wizard-budget":"मासिक बजट (वैकल्पिक, समान मुद्रा)","wizard-provenance":"उपयोग के आंकड़ों का आधार"},
 hinglish:{"wizard-users":"Monthly active users (sirf context)","wizard-runtime":"Monthly compute instance-hours total","wizard-requests":"Monthly requests (total count)","wizard-storage":"Average storage GB-month","wizard-transfer":"Outbound data GB/month","wizard-region":"Deployment region ya location","wizard-currency":"Comparison ki currency","wizard-budget":"Monthly budget (optional, same currency)","wizard-provenance":"Workload figures ka basis"}
};
const candidateLabels={
 en:{provider:"Provider / path",name:"Candidate / exact service configuration",rateRuntime:"Compute cost per instance-hour",rateRequests:"Cost per one million requests",rateStorage:"Storage cost per GB-month",rateTransfer:"Outbound transfer cost per GB",fixed:"Total fixed monthly fees",source:"Official HTTPS pricing URL (no query)",date:"Manual rate checked date"},
 hi:{provider:"प्रदाता / विकल्प",name:"विकल्प / सेवा की सटीक कॉन्फ़िगरेशन",rateRuntime:"कंप्यूट प्रति इंस्टेंस-घंटा दर",rateRequests:"दस लाख रिक्वेस्ट की दर",rateStorage:"स्टोरेज प्रति GB-माह दर",rateTransfer:"आउटबाउंड डेटा प्रति GB दर",fixed:"कुल निश्चित मासिक शुल्क",source:"आधिकारिक HTTPS दर का URL (बिना क्वेरी)",date:"दर खुद जांचने की तारीख"},
 hinglish:{provider:"Provider / option",name:"Candidate / exact service config",rateRuntime:"Compute cost per instance-hour",rateRequests:"10 lakh requests ki rate",rateStorage:"Storage cost per GB-month",rateTransfer:"Outbound data per GB rate",fixed:"Fixed monthly fees total",source:"Official HTTPS pricing URL (query nahi)",date:"Rate check karne ki date"}
};
const productNames={
 hi:{ecommerce:"ईकॉमर्स",delivery:"खाना ऑर्डर / डिलीवरी",saas:"SaaS",seo:"SEO प्लेटफॉर्म",payments:"पेमेंट्स",video:"वीडियो एडिटिंग",ai:"AI ऐप",website:"वेबसाइट",mobile:"मोबाइल ऐप",qr:"QR वाहन संपर्क","parking-tow":"पार्किंग / टोइंग",other:"अन्य प्रोजेक्ट"},
 hinglish:{ecommerce:"Ecommerce",delivery:"Food ordering / delivery",saas:"SaaS",seo:"SEO platform",payments:"Payments",video:"Video editing",ai:"AI app",website:"Website",mobile:"Mobile app",qr:"QR vehicle contact","parking-tow":"Parking / towing",other:"Custom project"}
};
const localizedStep={en:["01 Product","02 Workload","03 Compare"],hi:["01 प्रोडक्ट","02 उपयोग","03 तुलना"],hinglish:["01 Product","02 Workload","03 Compare"]};
const provenanceLabels={en:["Unknown / not measured yet","User-entered estimate","User-entered measured usage"],hi:["अज्ञात / अभी मापा नहीं","यूज़र का अनुमान","यूज़र का मापा उपयोग"],hinglish:["Unknown / abhi measure nahi","User ka estimate","User ka measured usage"]};
const copy={en:english,hi:hindi,hinglish};
function labelText(control,value,lang){const label=control?.closest('label');if(!label)return;const text=[...label.childNodes].find(n=>n.nodeType===3&&n.textContent.trim());if(text)text.textContent=value;else label.insertBefore(document.createTextNode(value),label.firstChild);label.lang=lang}
export function applyWizardLanguage(key){const chosen=Object.hasOwn(copy,key)?key:'en',lang=chosen==='hi'?'hi':'en';for(const [id,value] of Object.entries(copy[chosen])){const e=document.getElementById(id);if(e){e.textContent=value;e.lang=lang}}
 for(const [id,value] of Object.entries(labels[chosen]))labelText(document.getElementById(id),value,lang);
 for(const prefix of ['candidateA','candidateB'])for(const [k,value] of Object.entries(candidateLabels[chosen]))labelText(document.getElementById(prefix+'-'+k),value,lang);
 for(const [i,value] of localizedStep[chosen].entries()){const e=document.querySelector('[data-progress="'+(i+1)+'"]');if(e){e.textContent=value;e.lang=lang}}
 const prov=document.getElementById('wizard-provenance');if(prov)provenanceLabels[chosen].forEach((value,i)=>{if(prov.options[i]){const opt=prov.options[i];if(!opt.hasAttribute('value'))opt.value=opt.textContent;opt.textContent=value}});
 for(const button of document.querySelectorAll('[data-product]')){const title=button.querySelector('strong');if(!title)continue;if(!title.dataset.english)title.dataset.english=title.textContent;title.textContent=productNames[chosen]?.[button.dataset.product]||title.dataset.english;title.lang=lang}
}
export function initWizardLanguage(){const select=document.getElementById('wizard-language');if(!select)return;select.addEventListener('change',()=>applyWizardLanguage(select.value));applyWizardLanguage(select.value)}
