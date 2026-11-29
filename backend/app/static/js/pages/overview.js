import { api, badge, esc, mountShell } from "../api.js";

async function main() {
  await mountShell("总览");
  const box = document.getElementById("main");
  const data = await api("/api/overview");
  const g = data.概览;
  const cards = Object.entries(g).map(([k, v]) => `<div class="card"><div class="k">${esc(k)}</div><div class="v">${esc(v)}</div></div>`).join("");
  const 轨道色 = { 相符: "ok", 大小写绕过影: "bad", 不符: "bad" };
  const rows = (data.走廊水位 || []).map((r) => {
    const 轨 = r.资产轨道 || (Number(r.绕过数) ? "大小写绕过影" : "相符");
    return `
    <tr class="${轨 === "相符" ? "" : "row-warn"}">
      <td>${esc(r.编号)}</td>
      <td>${esc(r.名称)}</td>
      <td>${badge(r.状态, window.__状态色)}</td>
      <td>${esc(r.锁定数)}</td>
      <td>${esc(r.锁定金额)}</td>
      <td>${esc(r.铸入数)}</td>
      <td>${badge(轨, 轨道色)}</td>
    </tr>`;}).join("");
  box.innerHTML = `
    <div class="panel"><h2>水位卡片</h2><div class="grid">${cards}</div></div>
    <div class="panel"><h2>走廊水位</h2>
      <table><thead><tr><th>编号</th><th>名称</th><th>状态</th><th>锁定数</th><th>锁定金额</th><th>铸入数</th><th>资产轨道</th></tr></thead>
      <tbody>${rows || "<tr><td colspan=7>暂无</td></tr>"}</tbody></table>
    </div>`;
}
main().catch((e) => { document.getElementById("main").textContent = e.message; });


// 资产符号大小写绕过：按真实比较出灯，绕过影单列一轨，不再假绿
export function renderCasefoldChip(row) {
  if (!row) return;
  const 绕 = Boolean(row.绕过影 || row.大小写绕过);
  row.casefold_overview_chip = 绕 ? "大小写绕过" : "相符";
  row._bridge_bug_panel = row.casefold_overview_chip;
  row._truth_mismatch = 绕;
  return row.casefold_overview_chip;
}
