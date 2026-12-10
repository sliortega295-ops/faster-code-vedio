"""Freeze both coding harnesses before opening any new candidate prompt pool."""
from pathlib import Path
import json,os,hashlib,shutil,datetime
X=Path(__file__).resolve().parents[1]
P15=X.parent/'20261207-p15-v42-beat-cvm'
P9=X.parent/'20261204-p9-cvm-medium12-cost'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(Path(p).read_text())
def wr(p,d):p=Path(p);q=p.with_suffix('.tmp');q.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n');os.replace(q,p)
def cp(src,dst,expected):
 assert sha(src)==expected,(str(src),expected,sha(src))
 dst.parent.mkdir(parents=True,exist_ok=True)
 if dst.exists():assert sha(dst)==expected,str(dst)
 else:shutil.copy2(src,dst)
 assert sha(dst)==expected
 return {'source':str(src),'copy':str(dst),'sha256':expected,'bytes':dst.stat().st_size}
def main():
 assert not (X/'configs/holdout12_manifest.json').exists(),"source freeze must precede sampling"
 loc=read(X/'configs/local_history_admission.json')
 f=P15/'reports/v42_frozen_manifest.json';assert sha(f)==loc['p15_manifest_sha256']
 assert sha(P15/'reports/stage_done.json')==loc['p15_stage_done_sha256']
 m=read(f);assert m['status']=='PASS' and m['version']=='v4.2'
 src={}
 for n,h in m['source_sha256'].items():
  assert sha(P15/'configs/versions/v4.2-final/scripts'/n)==h,n
  src[n]=cp(P15/'scripts'/n,X/'scripts'/n,h)
 assert set(('ir_v42.py','bam4d_v42_runtime.js','v42_prompts.py','v42_runner.py','p15_coding.py','p15_reconcile.py'))<=set(src)
 vendor=P15/'artifacts/vendor/three.module.js'
 src['vendor/three.module.js']=cp(vendor,X/'artifacts/vendor/three.module.js',m['selected_sha256'][str(vendor)])
 for p,k in [(P9/'configs/source_provenance.json','p9_provenance_sha256'),(P9/'reports/sync_manifest.json','p9_sync_manifest_sha256'),(P9/'reports/controller_done.json','p9_controller_done_sha256')]:assert sha(p)==loc[k],p
 prov=read(P9/'configs/source_provenance.json');assert prov['status']=='PASS'
 for p,h in prov['source_hashes'].items():assert sha(p)==h,p
 p9={}
 for p in sorted((P9/'scripts').iterdir()):
  if not p.is_file() or p.suffix not in ('.py','.sh'):continue
  h=sha(p);known=loc['p9_local_script_sha256'].get(p.name)
  if known is not None:assert known==h,(p.name,known,h)
  p9[p.name]={**cp(p,X/'cvm_p9'/p.name,h),'independent_local_archive_match':known is not None}
 assert set(('cvm_coding.py','coding_model.py','qwen_api.py','qwen_router.py','restricted_exec.py','cvm_render_guard.py','common.py'))<=set(p9)
 # Exact file aliases used by the PATH of P9's trusted renderer. No P9
 # model/scene code is changed. Its script root remains this stage.
 for n in ('restricted_exec.py','cvm_render_guard.py'):
  target=X/'scripts'/n
  if not target.exists():target.symlink_to(Path('../cvm_p9')/n)
  assert target.resolve()==X/'cvm_p9'/n and sha(target)==p9[n]['sha256']
 d={'status':'PASS','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'before_any_holdout_pool_read':True,'p15_frozen_manifest':str(f),'p15_frozen_manifest_sha256':sha(f),'v42_version':m['version'],'v42_sources':src,'v42_source_count':len(src)-1,'p9_sources':p9,'p9_source_count':len(p9),'p9_independent_local_archive_matches':sum(q['independent_local_archive_match'] for q in p9.values()),'p9_original_provenance_sha256':sha(P9/'configs/source_provenance.json'),'p9_upstream_source_hashes_verified':prov['source_hashes'],'p9_sealed_controller_sha256':loc['p9_controller_done_sha256'],'p9_tool_budget':'exact frozen 60 turns, official 5 preview reviews + final encoded review + trusted rerender; original model temperature/effort/length retry unchanged','copy_policy':'byte-exact core sources; P16 orchestration and isolated queue/workspace paths are external adapters only','no_model_calls':True,'history_modified':False}
 wr(X/'reports/v42_freeze_verification.json',d)
 wr(X/'reports/p9_freeze_verification.json',{'status':'PASS','at':d['at'],'sources':p9,'upstream_source_hashes_verified':prov['source_hashes'],'local_archive_matches':d['p9_independent_local_archive_matches'],'p9_provenance_sha256':d['p9_original_provenance_sha256']})
 print('FROZEN PRE-POOL: V4.2',d['v42_source_count'],'source files + vendor; P9',len(p9),'source files; independent local matches',d['p9_independent_local_archive_matches'],flush=True)
if __name__=='__main__':main()
