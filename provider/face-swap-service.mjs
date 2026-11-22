import {SpicyAPI, photoMime, sha256Hex, usdMicros} from './spicy.mjs';

export const FACE_MODEL = 'spicyapi/face-swap-video-v1/video-edit';
export const TEMPLATE = 'https://v3b.fal.media/files/b/0ab38ac0/TSplaiiVpOrAmIEyno43-_parallel-vision-8e5754bb-e8e2-4c72-8cd7-6557aa79c8dd.mp4';
export const MAX_IMAGE_BYTES = 3 * 1024 * 1024;
export const MAX_JOB_USD = '2.00';
export const DAILY_TOTAL_USD = '3.00';
const terminal = new Set(['succeeded', 'failed', 'canceled', 'cancelled', 'expired']);
const idPattern = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

const encoder = new TextEncoder();
function response(data, status=200) {
  return Response.json(data,{status,headers:{'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','X-Robots-Tag':'noindex, nofollow'}});
}
function fail(message,status=400){return response({ok:false,error:message},status)}
function isHex(s){return typeof s==='string' && /^[a-f0-9]{64}$/.test(s)}
function bytesFromBase64(s){
  if(typeof s!=='string'||s.length>Math.ceil(MAX_IMAGE_BYTES/3)*4+8||s.length<10||!/^[A-Za-z0-9+/]+={0,2}$/.test(s))throw Error('Invalid image encoding.');
  const bin=atob(s),bytes=new Uint8Array(bin.length);
  if(bytes.length>MAX_IMAGE_BYTES||!bytes.length)throw Error('Choose a JPG, PNG or WebP photo under 3 MB.');
  for(let i=0;i<bin.length;i++)bytes[i]=bin.charCodeAt(i);
  photoMime(bytes);
  return bytes;
}
function base64UrlDecode(s){
  if(typeof s!=='string'||!/^[A-Za-z0-9_-]+$/.test(s))throw Error('Invalid identity proof.');
  const raw=atob(s.replace(/-/g,'+').replace(/_/g,'/')+'='.repeat((4-s.length%4)%4));
  return Uint8Array.from(raw,c=>c.charCodeAt(0));
}
async function verifyProof(token,photoHash,secret,now=Date.now()){
  if(typeof secret!=='string'||secret.length<32)throw Error('A trusted identity verifier is not configured.');
  if(typeof token!=='string'||token.length>4000)throw Error('Identity verification is required.');
  const parts=token.split('.');
  if(parts.length!==2)throw Error('Invalid identity proof.');
  const data=base64UrlDecode(parts[0]),sig=base64UrlDecode(parts[1]);
  const key=await crypto.subtle.importKey('raw',encoder.encode(secret),{name:'HMAC',hash:'SHA-256'},false,['verify']);
  if(!(await crypto.subtle.verify('HMAC',key,sig,encoder.encode(parts[0]))))throw Error('Invalid identity proof signature.');
  const proof=JSON.parse(new TextDecoder().decode(data));
  if(proof.aud!=='synthkiss-face-swap'||proof.faceSha256!==photoHash||proof.ageVerified!==true||
      proof.faceMatchVerified!==true||proof.consented!==true||!/^[-\w]{6,128}$/.test(proof.sub||'')||
      !Number.isSafeInteger(proof.exp)||proof.exp*1000<=now||proof.exp*1000>now+3600_000||
      !Number.isSafeInteger(proof.iat)||proof.iat*1000>now+60_000)throw Error('Identity proof has expired or does not match this face.');
  return proof.sub;
}
function essentials(env) {
  if(!env.SYNTHKISS_DB || !env.SYNTHKISS_RESULTS || !env.SYNTHKISS_SPICY_API_KEY ||
     !env.SYNTHKISS_IDENTITY_HMAC_SECRET)throw Error('Synthkiss backend configuration is incomplete.');
  return new SpicyAPI(env.SYNTHKISS_SPICY_API_KEY);
}
function jobToken(req,body){
  const t=req.headers.get('X-Synthkiss-Job-Token')||body?.token;
  if(typeof t!=='string'||!idPattern.test(t))throw Error('A private job token is required.');
  return t;
}
async function getJob(env,id,token){
  if(!idPattern.test(id||''))throw Error('Invalid job id.');
  const row=await env.SYNTHKISS_DB.prepare('SELECT * FROM face_swap_jobs WHERE id=?').bind(id).first();
  if(!row || await sha256Hex(encoder.encode(token))!==row.token_sha256)throw Error('Job not found or not authorized.');
  return row;
}
function safeOutputUrl(raw){
  const u=new URL(raw);
  if(u.protocol!=='https:'||u.username||u.password||u.port||
      !(u.hostname==='spicyapi.ai'||u.hostname.endsWith('.spicyapi.ai')||
        u.hostname.endsWith('.r2.cloudflarestorage.com')))throw Error('Provider returned an unexpected media host.');
  return u;
}
async function saveOutput(env,id,url){
  const target=safeOutputUrl(url);
  const res=await fetch(target,{redirect:'error',signal:AbortSignal.timeout(60000)});
  if(!res.ok||!res.body||Number(res.headers.get('content-length')||0)>100_000_000)throw Error('Private video delivery failed.');
  const mime=(res.headers.get('content-type')||'').split(';')[0];
  if(!['video/mp4','application/octet-stream'].includes(mime))throw Error('Provider output is not MP4.');
  const key='face-swaps/'+id+'.mp4';
  await env.SYNTHKISS_RESULTS.put(key,res.body,{httpMetadata:{contentType:'video/mp4'}});
  return key;
}
function requireSameOrigin(request){
  const origin=request.headers.get('Origin');
  if(!origin||origin!==new URL(request.url).origin)throw Error('This action must be initiated from Synthkiss.');
}
export async function runFaceSwap(request,env,action){
  const now=Date.now();
  try{
    if(action==='config'&&request.method==='GET'){
      const ready=!!(env.SYNTHKISS_DB&&env.SYNTHKISS_RESULTS&&env.SYNTHKISS_SPICY_API_KEY&&env.SYNTHKISS_IDENTITY_HMAC_SECRET);
      return response({ready,model:FACE_MODEL,template:'shoreline-001',requiresVerifiedIdentity:true,maxJobUsd:MAX_JOB_USD});
    }
    const client=essentials(env);
    if(action==='quote'&&request.method==='POST'){
      requireSameOrigin(request);
      if(Number(request.headers.get('content-length')||0)>4_500_000)return fail('Image is too large.',413);
      let body=await request.json();
      if(body.templateId!=='shoreline-001'||body.consent!==true||body.isAdult!==true)throw Error('Template, informed consent and adulthood must be confirmed.');
      const bytes=bytesFromBase64(body.imageBase64);
      const photoHash=await sha256Hex(bytes);
      const sub=await verifyProof(body.identityProof,photoHash,env.SYNTHKISS_IDENTITY_HMAC_SECRET,now);
      const since=new Date(now-86_400_000).toISOString();
      const limit=await env.SYNTHKISS_DB.prepare('SELECT COUNT(*) AS n FROM face_swap_jobs WHERE subject=? AND created_at>?').bind(sub,since).first();
      if(Number(limit?.n)>=3)return fail('Daily quote limit reached.',429);
      const upload=await client.uploadPhoto(bytes);
      const input={model:FACE_MODEL,input:{video_url:TEMPLATE,reference_image_url:upload.uri,style:'realistic'}};
      const quote=await client.quote(input);
      if(usdMicros(quote.maxCharge)>usdMicros(MAX_JOB_USD))return fail('Provider quote exceeds the approved job ceiling.',409);
      const id=crypto.randomUUID(),token=crypto.randomUUID(),createdAt=new Date(now).toISOString();
      await env.SYNTHKISS_DB.prepare(
        "INSERT INTO face_swap_jobs (id,subject,face_sha256,token_sha256,provider_request,quote_json,photo_expires_at,key_fingerprint,max_micros,expires_at,created_at,state) VALUES (?,?,?,?,?,?,?,?,?,?,?,'quoted')"
      ).bind(id,sub,photoHash,await sha256Hex(encoder.encode(token)),JSON.stringify(input),JSON.stringify(quote),
        upload.expiresAt,await client.keyFingerprint(),usdMicros(quote.maxCharge),quote.expiresAt,createdAt).run();
      return response({ok:true,jobId:id,token,estimatedCost:quote.estimatedCost,maxCharge:quote.maxCharge,currency:'USD',expiresAt:quote.expiresAt});
    }
    if(action==='confirm'&&request.method==='POST'){
      requireSameOrigin(request);
      const body=await request.json();
      const token=jobToken(request,body);
      const row=await getJob(env,body.jobId,token);
      if(row.state!=='quoted')return fail('This job has already been submitted or expired. Check its status.',409);
      if(Date.parse(row.expires_at)<=now||Date.parse(row.photo_expires_at)<=now)return fail('Quote expired. Request another.',409);
      if(body.approvedMaxUsd!==JSON.parse(row.quote_json).maxCharge)return fail('Confirm the exact maximum quote first.',409);
      const day=new Date(now).toISOString().slice(0,10);
      const reservation=await env.SYNTHKISS_DB.batch([
        env.SYNTHKISS_DB.prepare('INSERT OR IGNORE INTO face_swap_budget(day,reserved_micros) VALUES (?,0)').bind(day),
        env.SYNTHKISS_DB.prepare("UPDATE face_swap_jobs SET state='submitting',budget_day=? WHERE id=? AND state='quoted' AND expires_at>? AND EXISTS(SELECT 1 FROM face_swap_budget WHERE day=? AND reserved_micros+?<=?)")
          .bind(day,row.id,new Date(now).toISOString(),day,row.max_micros,usdMicros(DAILY_TOTAL_USD)),
        env.SYNTHKISS_DB.prepare("UPDATE face_swap_budget SET reserved_micros=reserved_micros+? WHERE day=? AND changes()=1")
          .bind(row.max_micros,day)
      ]);
      if(Number(reservation[1]?.meta?.changes)!==1)return fail('Daily budget exhausted or job already submitted.',409);
      const plan={id:row.id,request:JSON.parse(row.provider_request),quote:JSON.parse(row.quote_json),
        photoExpiresAt:row.photo_expires_at,keyFingerprint:row.key_fingerprint};
      let submitted;
      try{submitted=await client.submit(plan,body.approvedMaxUsd);}
      catch{
        // Never automatically retry an uncertain paid submission. Budget stays reserved.
        await env.SYNTHKISS_DB.prepare("UPDATE face_swap_jobs SET state='submission_unknown',error_message='Confirm task in SpicyAPI Logs; do not retry automatically.' WHERE id=? AND state='submitting'").bind(row.id).run();
        return fail('Submission outcome unknown. Check the provider task log before another attempt.',502);
      }
      await env.SYNTHKISS_DB.prepare("UPDATE face_swap_jobs SET task_id=?,state='processing' WHERE id=? AND state='submitting'").bind(submitted.taskId,row.id).run();
      return response({ok:true,jobId:row.id,state:'processing'});
    }
    if(action==='status'&&request.method==='GET'){
      const url=new URL(request.url),id=url.searchParams.get('jobId');
      const row=await getJob(env,id,jobToken(request));
      if(!row.task_id||terminal.has(row.state)||row.state==='submission_unknown'){
        return response({ok:true,state:row.state,cost:row.settled_cost,resultReady:!!row.result_key});
      }
      const live=await client.status(row.task_id);
      if(!terminal.has(live.state))return response({ok:true,state:live.state,cost:null,resultReady:false});
      const succeeded=live.state==='succeeded'&&Array.isArray(live.assets)&&live.assets.length>0;
      let resultKey=null;
      if(succeeded){
        try{resultKey=await saveOutput(env,row.id,live.assets[0]);}
        catch{return response({ok:true,state:'delivery_pending',cost:live.cost,resultReady:false});}
      }
      const total=typeof live.cost==='string'?usdMicros(live.cost):row.max_micros;
      const refund=Math.max(0,row.max_micros-(succeeded?Math.min(total,row.max_micros):0));
      const state=succeeded?'succeeded':'failed';
      const updates=await env.SYNTHKISS_DB.batch([
        env.SYNTHKISS_DB.prepare("UPDATE face_swap_jobs SET state=?,settled_cost=?,result_key=? WHERE id=? AND state='processing'")
          .bind(state,live.cost||null,resultKey,row.id),
        env.SYNTHKISS_DB.prepare('UPDATE face_swap_budget SET reserved_micros=MAX(0,reserved_micros-?) WHERE day=? AND changes()=1')
          .bind(refund,row.budget_day)
      ]);
      return response({ok:true,state,cost:live.cost,resultReady:!!resultKey});
    }
    if(action==='result'&&request.method==='GET'){
      const id=new URL(request.url).searchParams.get('jobId');
      const row=await getJob(env,id,jobToken(request));
      if(row.state!=='succeeded'||!row.result_key)return fail('Result is not ready.',404);
      const obj=await env.SYNTHKISS_RESULTS.get(row.result_key);
      if(!obj)return fail('Result has expired.',404);
      return new Response(obj.body,{headers:{'Content-Type':'video/mp4','Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff','Content-Disposition':'attachment; filename="synthkiss-shoreline.mp4"'}});
    }
    return fail('Not found.',404);
  }catch(e){
    const message=e instanceof Error?e.message:'Request could not be completed.';
    const configuration=message.includes('not configured')||message.includes('configuration is incomplete');
    // Do not disclose upstream secrets, request payloads or personal details.
    const safe=message.replace(/sk-spicy-[a-zA-Z0-9_-]+/g,'[REDACTED]');
    return fail(safe,configuration?503:400);
  }
}

export const _test={verifyProof,bytesFromBase64,safeOutputUrl};
