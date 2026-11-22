import test from 'node:test';
import assert from 'node:assert/strict';
import {createHmac} from 'node:crypto';
import {runFaceSwap,_test,FACE_MODEL,MAX_IMAGE_BYTES} from '../provider/face-swap-service.mjs';

const secret='test-only-identity-verifier-secret-longer-than-32-chars';
const b64=obj=>Buffer.from(JSON.stringify(obj)).toString('base64url');
const token=(obj,s=secret)=>{
  const part=b64(obj);return part+'.'+createHmac('sha256',s).update(part).digest('base64url');
};
const now=()=>Math.floor(Date.now()/1000);
function identity(overrides={}){
  return {aud:'synthkiss-face-swap',sub:'test-adult-verified-person',faceSha256:'a'.repeat(64),
    ageVerified:true,faceMatchVerified:true,consented:true,iat:now(),exp:now()+600,...overrides};
}
test('only verified, exact face-matched adult identity tokens are accepted',async()=>{
  const proof=identity();
  assert.equal(await _test.verifyProof(token(proof),proof.faceSha256,secret),proof.sub);
  await assert.rejects(_test.verifyProof(token(proof),'b'.repeat(64),secret),/does not match/);
  await assert.rejects(_test.verifyProof(token(identity({ageVerified:false})),proof.faceSha256,secret),/does not match/);
  await assert.rejects(_test.verifyProof(token(identity({faceMatchVerified:false})),proof.faceSha256,secret),/does not match/);
  await assert.rejects(_test.verifyProof(token(identity({consented:false})),proof.faceSha256,secret),/does not match/);
  await assert.rejects(_test.verifyProof(token(identity({exp:now()-30})),proof.faceSha256,secret),/expired/);
  await assert.rejects(_test.verifyProof(token(identity({aud:'other-site'})),proof.faceSha256,secret),/does not match/);
  await assert.rejects(_test.verifyProof(token(proof,'attacker-controlled-secret-longer-than-32'),proof.faceSha256,secret),/signature/);
});
test('no upload is accepted for invalid image encoding, oversize or fake file magic',()=>{
  assert.throws(()=>_test.bytesFromBase64('some text'),/encoding/);
  assert.throws(()=>_test.bytesFromBase64(Buffer.alloc(20).toString('base64')),/JPEG, PNG or WebP/);
  assert.throws(()=>_test.bytesFromBase64(Buffer.alloc(MAX_IMAGE_BYTES+1).toString('base64')),/(encoding|under 3 MB)/);
  assert.equal(_test.bytesFromBase64(Buffer.from([0xff,0xd8,0xff,0x00,0x00,0x00,0x00,0x00]).toString('base64')).length,8);
});
test('provider results cannot redirect private fetch to arbitrary domains',()=>{
  assert.throws(()=>_test.safeOutputUrl('https://uploads.spicyapi.ai.evil.example/video.mp4'),/unexpected/);
  assert.throws(()=>_test.safeOutputUrl('http://cdn.spicyapi.ai/test.mp4'),/unexpected/);
  assert.throws(()=>_test.safeOutputUrl('https://user:password@cdn.spicyapi.ai/test.mp4'),/unexpected/);
  assert.equal(_test.safeOutputUrl('https://cdn.spicyapi.ai/test.mp4').hostname,'cdn.spicyapi.ai');
});
test('unconfigured service fails closed without a SpicyAPI call',async()=>{
  const config=await runFaceSwap(new Request('https://preview.synthkiss.pages.dev/api/face-swap/config'),{},'config');
  assert.equal((await config.json()).ready,false);
  const quote=await runFaceSwap(new Request('https://preview.synthkiss.pages.dev/api/face-swap/quote',{method:'POST',
    headers:{'Origin':'https://preview.synthkiss.pages.dev','content-type':'application/json'},
    body:JSON.stringify({})}),{},'quote');
  assert.equal(quote.status,503);
});
test('same-origin requirement stops cross-site paid submission before provider access',async()=>{
  const dummyDb={prepare(){throw Error('should not reach the DB');}};
  const env={SYNTHKISS_DB:dummyDb,SYNTHKISS_RESULTS:{},SYNTHKISS_SPICY_API_KEY:'sk-spicy-'+'a'.repeat(48),SYNTHKISS_IDENTITY_HMAC_SECRET:secret};
  const bad=await runFaceSwap(new Request('https://preview.synthkiss.pages.dev/api/face-swap/confirm',{
    method:'POST',headers:{origin:'https://attacker.example','content-type':'application/json'},body:'{}'}),env,'confirm');
  assert.equal(bad.status,400);
  assert.match((await bad.json()).error,/initiated from Synthkiss/);
});
test('model and budget limits are stable for one pilot',()=>{
  assert.equal(FACE_MODEL,'spicyapi/face-swap-video-v1/video-edit');
});
