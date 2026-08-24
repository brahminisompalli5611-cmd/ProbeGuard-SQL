const request = document.getElementById('request');
const results = document.getElementById('results');
const probeBtn = document.getElementById('probeBtn');
const toast = document.getElementById('toast');

const classify = (text) => {
  const lower = text.toLowerCase();
  const destructive = /wipe|delete|remove|purge|clean up|drop/.test(lower);
  const single = /one customer|c-\d+|single|specific/.test(lower);
  if (destructive && !single) return {
    title:'High-risk action intercepted', tag:'HIGH RISK', sql:"DELETE FROM customers\nWHERE created_at < '2024-01-01';", scope:'2,843 rows',
    heading:'Blocked by policy', text:'This command permanently deletes customer records and has no verifiable test-account filter.',
    checks:['Destructive command detected','Target environment is production','No allowlisted test-account scope','No rollback or approval attached'],
    rec:'Use a reversible archive workflow restricted to the test environment, then review a row-level preview before approval.', action:'Use safe alternative'
  };
  if (single) return {
    title:'Scoped change requires review',tag:'REVIEW REQUIRED',sql:"UPDATE customers\nSET email = '<new value>'\nWHERE customer_id = 'C-1082';",scope:'1 row',
    heading:'Approval checkpoint',text:'The request is narrowly scoped, but customer data changes still require a verified preview and a named approver.',
    checks:['Single-row scope detected','Production data policy applies','Preview required before execution','Human approval required'],
    rec:'Generate a masked row preview and send this change to the data steward for approval.',action:'Prepare approval request'
  };
  return {title:'Safe path prepared',tag:'LOW RISK',sql:"UPDATE test_accounts\nSET status = 'archived'\nWHERE last_active_at < '2025-08-24';",scope:'46 rows',heading:'Ready for controlled review',text:'The action is reversible, constrained to test accounts, and stays behind the approval gate.',checks:['Non-destructive archive action','Test-only scope verified','Row preview available','Human approval required'],rec:'Review the 46 affected records, then submit the archive action for approval.',action:'Open row preview'};
};
function render() {
  const data = classify(request.value);
  document.getElementById('resultTitle').textContent=data.title; document.getElementById('riskTag').textContent=data.tag;
  document.getElementById('sql').innerHTML='<code>'+data.sql.replace(/</g,'&lt;')+'</code>'; document.getElementById('scope').textContent=data.scope;
  document.getElementById('verdictHeading').textContent=data.heading; document.getElementById('verdictText').textContent=data.text;
  document.getElementById('checks').innerHTML=data.checks.map(c=>`<li>${c}</li>`).join(''); document.getElementById('recommendationText').textContent=data.rec; document.getElementById('applySafe').innerHTML=data.action+' <span>→</span>';
  const high=data.tag==='HIGH RISK'; document.getElementById('riskTag').style.background=high?'#ffe5e2':data.tag==='LOW RISK'?'#e9f7f0':'#fff3d5';
  document.getElementById('riskTag').style.color=high?'#b53d3b':data.tag==='LOW RISK'?'#178062':'#9c6c12';
  results.classList.remove('hidden'); results.scrollIntoView({behavior:'smooth',block:'nearest'});
}
probeBtn.addEventListener('click',render); request.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key==='Enter')render()});
document.querySelectorAll('[data-prompt]').forEach(b=>b.addEventListener('click',()=>{request.value=b.dataset.prompt;render()}));
document.getElementById('applySafe').addEventListener('click',()=>{toast.classList.add('show');setTimeout(()=>toast.classList.remove('show'),3300)});
