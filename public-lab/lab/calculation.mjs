const SCALE=1000000n;
function decimal(s, label, max=1000000000n*SCALE) {
  if(typeof s!=='string'||!/^\d{1,10}(?:\.\d{1,6})?$/.test(s.trim())) throw new Error(label+' must be a non-negative number (up to 6 decimal places).');
  const [a,b='']=s.trim().split('.');const x=BigInt(a)*SCALE+BigInt(b.padEnd(6,'0'));
  if(x>max) throw new Error(label+' is too large.');
  return x;
}
export function estimate({rate,hours,count,fixed}) {
  const r=decimal(rate,'Hourly rate'),h=decimal(hours,'Runtime hours',744n*SCALE),f=decimal(fixed,'Fixed charges');
  if(typeof count!=='string'||!/^\d{1,9}$/.test(count.trim()))throw new Error('Instance count must be a whole number.');
  const n=BigInt(count.trim());if(n>1000000n)throw new Error('Instance count must be at most 1,000,000.');
  const variableNano=r*h*n; const totalNano=variableNano+f*SCALE; // exact units scaled by 10^12
  function rounded(x){return ((x+5000000000n)/10000000000n).toString();}
  return {variable:rounded(variableNano),fixed:rounded(f*SCALE),total:rounded(totalNano)};
}
export function formatCents(cents,currency){if(!['USD','INR','EUR','GBP'].includes(currency))throw new Error('Unsupported currency');const padded=cents.padStart(3,'0');const whole=padded.slice(0,-2).replace(/\B(?=(\d{3})+(?!\d))/g,',');return currency+' '+whole+'.'+padded.slice(-2);}
