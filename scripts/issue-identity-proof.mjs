// Operator-only proof for a CLOSED pilot, not a public verification service.
// Use only AFTER manual verification of adult ID, live selfie, and exact reference photo.
// Keep the signing secret exclusively in Cloudflare and the operator's private environment.
import {readFile} from 'node:fs/promises';
import {createHash,createHmac} from 'node:crypto';
const [subject,photo,flag]=process.argv.slice(2);
if(!/^[-\w]{6,128}$/.test(subject||'')||!photo||flag!=='--verified-in-person'){
 console.error('Usage: node scripts/issue-identity-proof.mjs <subject-id> <face-photo> --verified-in-person');
 process.exit(1);
}
const key=process.env.SYNTHKISS_IDENTITY_HMAC_SECRET;
if(typeof key!=='string'||key.length<32)throw Error('Missing private identity signing secret.');
const data=await readFile(photo);
if(!data.length||data.length>3*1024*1024)throw Error('Photo must be 1 byte to 3 MB.');
const faceSha256=createHash('sha256').update(data).digest('hex');
const now=Math.floor(Date.now()/1000);
const payload={aud:'synthkiss-face-swap',sub:subject,faceSha256,
 ageVerified:true,faceMatchVerified:true,consented:true,iat:now,exp:now+15*60};
const part=Buffer.from(JSON.stringify(payload)).toString('base64url');
const signature=createHmac('sha256',key).update(part).digest('base64url');
console.log(part+'.'+signature);
console.error('Pilot-only proof issued. Valid for 15 minutes. Do not log or store in GitHub.');
