// Local-only mock: no network, no token storage. Wire to your own HTTPS
// pairing/approval API; keep secrets in OS credential store, never here.
if("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js");
const $=id=>document.getElementById(id);
$("pair").onclick=()=>{$("pairMsg").textContent=/^\d{6}$/.test($("code").value)?"Code format ok (mock, not paired).":"Enter a 6-digit code.";};
$("send").onclick=()=>{const v=$("msg").value.trim();if(!v)return;
 $("log").innerHTML+=`<p><b>You:</b> ${v.replace(/</g,"&lt;")}</p><p><b>NOROTRON:</b> mock reply, connect your local API.</p>`;$("msg").value="";};
