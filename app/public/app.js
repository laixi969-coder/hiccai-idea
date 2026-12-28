(() => {
  "use strict";

  const state = {
    bootstrap: null,
    casesById: new Map(),
    opsById: new Map(),
    activeCategory: "ALL",
    mixerOpIds: [],
    lastForge: null,
    activeDemoIdx: 0,
  };

  const PRESETS = {
    liruotao: {
      brand: "李若桃手作酸奶铺（木甑现蒸白糯米酸奶）",
      brief: "2027年年度推广，全国已破800店冲刺1500+店，B端吸引优质老餐饮加盟商，C端提升大众消费复购与品牌喜爱度",
      constraints: "古茗/茉酸奶与山寨店都在抄糯米酸奶、酸奶冬季冷饮淡季魔咒、B端加盟商被快招割怕、拒绝空洞汉服国风套话与2027羊年烂梗",
      medium: "all",
      seed: "liruotao2027",
    },
    earbuds: {
      brand: "静界 QuietEdge 无线降噪耳机（¥399）",
      brief: "国产新锐降噪耳机小预算冷启动，打破国际大牌高溢价与参数表内卷，切入早晚高峰地铁通勤场景",
      constraints: "XS码极小预算仅够2-3块地铁换乘通道灯箱+社媒自然传播，无明星，不能靠-50dB实验室参数吹牛",
      medium: "all",
      seed: "demo1",
    },
    ev: {
      brand: "零界电车（城市家庭纯电 SUV）",
      brief: "在新能源车市狂卷冰箱彩电大沙发与百公里加速参数的红海里，重新建立有辨识度的国民心智与试驾转化",
      constraints: "预算有限不买车展顶流明星，需要同时打通短视频破圈与线下商圈试驾转化",
      medium: "video",
      seed: "ev2027",
    },
  };

  const $ = (sel) => document.querySelector(sel);
  const $$ = (sel) => Array.from(document.querySelectorAll(sel));

  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  let toastTimer = null;
  function showToast(msg) {
    const el = $("#toast");
    el.textContent = msg;
    el.classList.remove("is-hidden");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.add("is-hidden"), 2600);
  }

  // Minimal safe Markdown renderer for demo decks & live AI output
  function renderMarkdown(md) {
    const lines = String(md || "").replace(/\r\n/g, "\n").split("\n");
    let html = "";
    let inList = false;
    let inTable = false;

    const inline = (txt) =>
      esc(txt)
        .replace(/`([^`]+)`/g, "<code>$1</code>")
        .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
        .replace(/\*([^*]+)\*/g, "<em>$1</em>");

    const closeList = () => {
      if (inList) { html += "</ul>"; inList = false; }
    };
    const closeTable = () => {
      if (inTable) { html += "</tbody></table>"; inTable = false; }
    };

    for (let i = 0; i < lines.length; i++) {
      const line = lines[i];
      if (/^\s*\|.*\|\s*$/.test(line)) {
        closeList();
        const cells = line.trim().slice(1, -1).split("|").map((c) => c.trim());
        if (!inTable) {
          const next = lines[i + 1] || "";
          if (/^\s*\|[\s:|-]+\|\s*$/.test(next)) {
            html += "<table><thead><tr>" + cells.map((c) => `<th>${inline(c)}</th>`).join("") + "</tr></thead><tbody>";
            inTable = true;
            i++;
            continue;
          }
        } else {
          html += "<tr>" + cells.map((c) => `<td>${inline(c)}</td>`).join("") + "</tr>";
          continue;
        }
      } else {
        closeTable();
      }

      if (/^###\s+/.test(line)) {
        closeList();
        html += `<h3>${inline(line.replace(/^###\s+/, ""))}</h3>`;
      } else if (/^##\s+/.test(line)) {
        closeList();
        html += `<h2>${inline(line.replace(/^##\s+/, ""))}</h2>`;
      } else if (/^#\s+/.test(line)) {
        closeList();
        html += `<h1>${inline(line.replace(/^#\s+/, ""))}</h1>`;
      } else if (/^>\s?/.test(line)) {
        closeList();
        html += `<blockquote>${inline(line.replace(/^>\s?/, ""))}</blockquote>`;
      } else if (/^\s*[-*]\s+/.test(line) || /^\s*\d+\.\s+/.test(line)) {
        if (!inList) { html += "<ul>"; inList = true; }
        html += `<li>${inline(line.replace(/^\s*(?:[-*]|\d+\.)\s+/, ""))}</li>`;
      } else if (line.trim() === "---") {
        closeList();
        html += "<hr />";
      } else if (line.trim() === "") {
        closeList();
      } else {
        closeList();
        html += `<p>${inline(line)}</p>`;
      }
    }
    closeList();
    closeTable();
    return html;
  }

  // Navigation switching
  function switchView(viewName) {
    $$(".nav-tab").forEach((b) => b.classList.toggle("is-active", b.dataset.view === viewName));
    $$(".view").forEach((v) => v.classList.toggle("is-active", v.id === `view-${viewName}`));
  }

  // Open Case Dossier Drawer
  function openDossier(caseId) {
    const c = state.casesById.get(caseId);
    if (!c) return;
    $("#dossierId").textContent = `${c.id} · ${c.region === "international" ? "国际顶奖" : "中国本土"} · ${c.year}`;
    const urlsHtml = (c.source_urls || [])
      .map((u) => `<a href="${esc(u)}" target="_blank" rel="noopener noreferrer">${esc(u)}</a>`)
      .join("<br />");

    $("#dossierContent").innerHTML = `
      <h2 class="drawer-title">${esc(c.brand)}《${esc(c.title)}》</h2>
      <div class="tag-row" style="margin-bottom:12px">
        <span class="tiny-tag">${esc(c.industry)}</span>
        <span class="tiny-tag">${esc(c.primary_medium)}</span>
        <span class="tiny-tag">${esc(c.agency)}</span>
        ${(c.operator_ids || []).map((o) => `<span class="tiny-tag op">${esc(o)}</span>`).join("")}
      </div>
      <div class="dossier-section">
        <h4>所获权威奖项</h4>
        <ul class="dossier-list">${(c.awards || []).map((a) => `<li>${esc(a)}</li>`).join("")}</ul>
      </div>
      <div class="dossier-section">
        <h4>原始商业课题 &amp; 死约束（RAW BRIEF）</h4>
        <p style="margin:0 0 6px"><strong>课题：</strong>${esc(c.raw_brief)}</p>
        <ul class="dossier-list">${(c.dead_constraints || []).map((d) => `<li>${esc(d)}</li>`).join("")}</ul>
      </div>
      <div class="dossier-section is-danger">
        <h4>被毙掉的第一反应平庸解（REJECTED CLICHÉS）</h4>
        <ul class="dossier-list">${(c.rejected_cliches || []).map((r) => `<li>${esc(r)}</li>`).join("")}</ul>
      </div>
      <div class="dossier-section">
        <h4>顿悟转折瞬间（CREATIVE LEAP）</h4>
        <p style="margin:0">${esc(c.creative_leap)}</p>
      </div>
      <div class="dossier-section">
        <h4>关键原句 / 主创心法</h4>
        <ul class="dossier-list">${(c.verbatim_quotes || []).map((q) => `<li>“${esc(q)}”</li>`).join("")}</ul>
      </div>
      <div class="dossier-section">
        <h4>评委正反两面锐评（红队语料）</h4>
        <p style="margin:0 0 4px"><strong>加分赞誉：</strong>${esc((c.jury_praise || []).join("；"))}</p>
        <p style="margin:0;color:var(--red)"><strong>挑刺警示：</strong>${esc((c.jury_critique || []).join("；"))}</p>
      </div>
      <div class="dossier-section">
        <h4>可验证结果 &amp; 数英原文溯源</h4>
        <p style="margin:0 0 8px">${esc(c.verified_result)}</p>
        <div style="font-family:var(--font-mono);font-size:12px;word-break:break-all">${urlsHtml}</div>
      </div>
    `;
    $("#dossierOverlay").classList.remove("is-hidden");
    $("#dossierOverlay").setAttribute("aria-hidden", "false");
  }

  function closeDossier() {
    $("#dossierOverlay").classList.add("is-hidden");
    $("#dossierOverlay").setAttribute("aria-hidden", "true");
  }

  // VIEW 1: FORGE
  async function runForgeSubmit(e) {
    if (e) e.preventDefault();
    const brand = $("#inputBrand").value.trim();
    const brief = $("#inputBrief").value.trim();
    const constraints = $("#inputConstraints").value.trim();
    const medium = $("#inputMedium").value;
    const seed = $("#inputSeed").value.trim() || "v1";
    const routes = $$("#routeToggles input:checked").map((el) => el.value);

    const res = await fetch("/api/forge", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ brand, brief, constraints, medium, seed, routes }),
    });
    const data = await res.json();
    if (!res.ok) {
      showToast(data.error || "碰撞请求失败");
      return;
    }

    state.lastForge = data;
    $("#forgeEmptyState").classList.add("is-hidden");
    $("#forgeResults").classList.remove("is-hidden");
    $("#forgeResultTitle").textContent = `${brand || "当前课题"} · 3 路线跨界碰撞卡（Seed: ${data.seed}）`;

    $("#domainRefsList").innerHTML = data.direct_domain_references
      .map(
        (c) => `
        <article class="ref-item" data-case-id="${esc(c.id)}">
          <div class="ref-meta"><span>${esc(c.industry)}</span><span>${c.region === "international" ? "国际" : "本土"} · ${c.year}</span></div>
          <h4 class="ref-title">${esc(c.brand)}《${esc(c.title)}》</h4>
          <p class="ref-cliche"><strong>被毙废稿：</strong>${esc((c.rejected_cliches || [])[0] || "")}</p>
          <p class="ref-critique"><strong>评委警示：</strong>${esc((c.jury_critique || [])[0] || "")}</p>
        </article>`
      )
      .join("");

    $("#collisionRoutesList").innerHTML = data.collision_routes
      .map(
        (card) => `
        <div class="route-card" data-route="${esc(card.route_key)}">
          <div>
            <h4>${esc(card.route_name)}</h4>
            <p class="route-desc">${esc(card.route_desc)}</p>
          </div>
          <div>
            ${card.operators
              .map(
                (o) => `
              <div class="op-block">
                <span class="op-code">${esc(o.id)}</span>
                <span class="op-name">${esc(o.name)}</span>
                <p class="op-question">自问：${esc(o.prompt_q)}</p>
              </div>`
              )
              .join("")}
          </div>
          <div class="bench-list">
            ${card.benchmark_cases
              .map(
                (bc) => `
              <button type="button" class="bench-link" data-case-id="${esc(bc.id)}">
                <strong>[${bc.region === "international" ? "国际" : "本土"}·${esc(bc.industry)}] ${esc(bc.brand)}《${esc(bc.title)}》</strong>
                <span>${esc(bc.creative_leap.slice(0, 68))}…</span>
              </button>`
              )
              .join("")}
          </div>
        </div>`
      )
      .join("");

    $("#superPromptArea").value = data.super_prompt;
    $("#aiOutputBand").classList.add("is-hidden");

    $$("#forgeResults [data-case-id]").forEach((el) => {
      el.addEventListener("click", () => openDossier(el.dataset.caseId));
    });
    showToast("已生成 3 条异质算子碰撞卡");
  }

  function loadVerifiedDemoDeck() {
    const demos = state.bootstrap?.demos || [];
    if (!demos.length) {
      showToast("未找到样板提案文件");
      return;
    }
    // Prefer 李若桃 demo if loaded or cycle between demos
    const brandVal = $("#inputBrand").value || "";
    let demo = demos.find((d) => brandVal.includes("李若桃") && d.filename.includes("李若桃"))
      || demos.find((d) => brandVal.includes("静界") && d.filename.includes("降噪耳机"))
      || demos[state.activeDemoIdx % demos.length];
    state.activeDemoIdx++;

    $("#forgeEmptyState").classList.add("is-hidden");
    $("#forgeResults").classList.remove("is-hidden");
    $("#aiOutputBand").classList.remove("is-hidden");
    $("#aiOutputBadge").textContent = "STAGE 2 VERIFIED DECK";
    $("#aiOutputHeading").textContent = `已验收完整样板案：${demo.title}`;
    $("#aiOutputBody").innerHTML = renderMarkdown(demo.content);
    $("#aiOutputBody").dataset.rawText = demo.content;
    $("#aiOutputBand").scrollIntoView({ behavior: "smooth", block: "start" });
    showToast(`已载入样板：${demo.title}`);
  }

  async function runByokAiGenerate() {
    const prompt = $("#superPromptArea").value.trim();
    if (!prompt) {
      showToast("请先点击「启动三路线算子碰撞」生成 Prompt");
      return;
    }
    const api_url = localStorage.getItem("hiccai_api_url") || "https://api.openai.com/v1/chat/completions";
    const model = localStorage.getItem("hiccai_model") || "gpt-4o-mini";
    const api_key = localStorage.getItem("hiccai_api_key") || "";

    if (!api_key) {
      showToast("请先配置你自己的 API Key（也可直接点击「复制完整 5 步工程 Prompt」）");
      openSettings();
      return;
    }

    const btn = $("#runAiBtn");
    btn.disabled = true;
    btn.textContent = "红队五步引擎推演中…";
    try {
      const res = await fetch("/api/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ api_url, model, api_key, prompt }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "生成失败");
      $("#aiOutputBand").classList.remove("is-hidden");
      $("#aiOutputBadge").textContent = `LIVE · ${data.model}`;
      $("#aiOutputHeading").textContent = "实时生成全媒介提案（已过红队指令）";
      $("#aiOutputBody").innerHTML = renderMarkdown(data.content);
      $("#aiOutputBody").dataset.rawText = data.content;
      $("#aiOutputBand").scrollIntoView({ behavior: "smooth", block: "start" });
      showToast("全媒介提案生成完成");
    } catch (err) {
      showToast(err.message);
    } finally {
      btn.disabled = false;
      btn.textContent = "AI 一键生成全媒介提案";
    }
  }

  // VIEW 2: 66-CASE ATLAS
  function renderAtlas() {
    const q = ($("#atlasSearch").value || "").trim().toLowerCase();
    const region = $("#atlasRegion").value;
    const medium = $("#atlasMedium").value;
    const op = $("#atlasOperator").value;

    const filtered = (state.bootstrap?.cases || []).filter((c) => {
      if (region !== "all" && c.region !== region) return false;
      if (medium !== "all" && c.primary_medium !== medium) return false;
      if (op !== "all" && !(c.operator_ids || []).includes(op)) return false;
      if (q) {
        const hay = `${c.title} ${c.brand} ${c.agency} ${c.industry} ${c.creative_leap} ${(c.tone_tags || []).join(" ")}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    $("#atlasCount").textContent = `显示 ${filtered.length} / ${state.bootstrap.cases.length} 条`;
    $("#atlasTable").innerHTML = filtered
      .map(
        (c) => `
        <article class="atlas-row" data-case-id="${esc(c.id)}">
          <div class="atlas-top">
            <span>${esc(c.id)} · ${c.year} · ${esc(c.industry)}</span>
            <span class="region-pill ${c.region === "international" ? "intl" : ""}">${c.region === "international" ? "国际顶奖" : "中国本土"} · ${esc(c.primary_medium)}</span>
          </div>
          <h3>${esc(c.brand)}《${esc(c.title)}》</h3>
          <p class="atlas-leap">${esc(c.creative_leap)}</p>
          <div class="tag-row">
            ${(c.operator_ids || []).map((id) => `<span class="tiny-tag op">${esc(id)}</span>`).join("")}
            ${(c.tone_tags || []).slice(0, 3).map((t) => `<span class="tiny-tag">${esc(t)}</span>`).join("")}
          </div>
        </article>`
      )
      .join("");

    $$("#atlasTable .atlas-row").forEach((row) => {
      row.addEventListener("click", () => openDossier(row.dataset.caseId));
    });
  }

  // VIEW 3: 47-OPERATOR LAB
  function renderOperators() {
    const ops = state.bootstrap?.operators || [];
    const cats = [
      { code: "ALL", name: `全部 (${ops.length})` },
      { code: "S", name: "策略卡位" },
      { code: "I", name: "洞察翻面" },
      { code: "N", name: "叙事结构" },
      { code: "V", name: "视觉实体" },
      { code: "A", name: "听觉声音" },
      { code: "C", name: "文案修辞" },
      { code: "M", name: "媒介黑客" },
    ];

    $("#opCategoryTabs").innerHTML = cats
      .map(
        (c) =>
          `<button type="button" class="cat-tab ${state.activeCategory === c.code ? "is-active" : ""}" data-cat="${c.code}">${c.name}</button>`
      )
      .join("");

    $$("#opCategoryTabs .cat-tab").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.activeCategory = btn.dataset.cat;
        renderOperators();
      });
    });

    const visible = state.activeCategory === "ALL" ? ops : ops.filter((o) => o.category_code === state.activeCategory);
    $("#operatorGrid").innerHTML = visible
      .map((o) => {
        const selected = state.mixerOpIds.includes(o.id);
        return `
          <button type="button" class="op-tile ${selected ? "is-selected" : ""}" data-op-id="${esc(o.id)}">
            <div class="op-tile-head"><span>${esc(o.id)} · ${esc(o.category_name)}</span><span>命中 ${o.case_count} 案</span></div>
            <strong>${esc(o.name)}</strong>
            <p>${esc(o.definition)}</p>
          </button>`;
      })
      .join("");

    $$("#operatorGrid .op-tile").forEach((tile) => {
      tile.addEventListener("click", () => toggleMixerOp(tile.dataset.opId));
    });
    renderMixerPanel();
  }

  function toggleMixerOp(opId) {
    const idx = state.mixerOpIds.indexOf(opId);
    if (idx >= 0) {
      state.mixerOpIds.splice(idx, 1);
    } else {
      if (state.mixerOpIds.length >= 3) {
        showToast("最多选择 3 个算子混搭（点击已选算子可移除）");
        return;
      }
      state.mixerOpIds.push(opId);
    }
    renderOperators();
  }

  function renderMixerPanel() {
    $("#mixerCount").textContent = String(state.mixerOpIds.length);
    if (!state.mixerOpIds.length) {
      $("#mixerSelected").innerHTML = `<div class="micro-note">尚未选择算子。建议跨类混搭，例如：1 个策略 + 1 个视觉/包装 + 1 个媒介黑客。</div>`;
      $("#mixerCases").innerHTML = "";
      return;
    }

    const selectedOps = state.mixerOpIds.map((id) => state.opsById.get(id)).filter(Boolean);
    $("#mixerSelected").innerHTML = selectedOps
      .map(
        (o) => `
        <div class="mixer-chip">
          <div class="mixer-chip-top"><span>${esc(o.id)} ${esc(o.name)}</span><button type="button" data-rm="${esc(o.id)}">×</button></div>
          <div style="margin-top:4px;font-size:12px">${esc(o.prompt_q)}</div>
        </div>`
      )
      .join("");

    $$("#mixerSelected button[data-rm]").forEach((btn) => {
      btn.addEventListener("click", () => toggleMixerOp(btn.dataset.rm));
    });

    const matchedIds = new Set();
    selectedOps.forEach((o) => (o.case_ids || []).forEach((cid) => matchedIds.add(cid)));
    const matchedCases = Array.from(matchedIds)
      .map((cid) => state.casesById.get(cid))
      .filter(Boolean)
      .slice(0, 6);

    $("#mixerCases").innerHTML =
      `<div class="field-label" style="margin-bottom:4px">实证参考案例（点击展开档案）：</div>` +
      matchedCases
        .map(
          (c) => `
          <button type="button" class="bench-link" data-case-id="${esc(c.id)}">
            <strong>${esc(c.brand)}《${esc(c.title)}》</strong>
            <span>${esc((c.operator_ids || []).join(" + "))} · ${esc(c.industry)}</span>
          </button>`
        )
        .join("");

    $$("#mixerCases [data-case-id]").forEach((btn) => {
      btn.addEventListener("click", () => openDossier(btn.dataset.caseId));
    });
  }

  // VIEW 4: RED-TEAM CRITIC & AI-SLOP SCANNER
  async function runCopyScan() {
    const text = $("#copyScanInput").value;
    if (!text.trim()) {
      $("#scanResultBox").innerHTML = `<p class="micro-note">请先粘贴一段待审文案或视频旁白。</p>`;
      return;
    }
    const res = await fetch("/api/scan-copy", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });
    const data = await res.json();

    let highlighted = esc(text);
    data.hits.forEach((h) => {
      const re = new RegExp(h.word.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "g");
      highlighted = highlighted.replace(re, `<mark class="slop-hit">${esc(h.word)}</mark>`);
    });

    const stampCls = data.total_hits === 0 ? "stamp-pass" : "stamp-red";
    $("#scanResultBox").innerHTML = `
      <div class="band-head" style="margin-bottom:10px">
        <span class="${stampCls}">纯净度 ${data.clean_score} / 100</span>
        <strong>${esc(data.verdict)}（共检出 ${data.total_hits} 处 AI 广告死词）</strong>
      </div>
      <div class="scan-highlight">${highlighted}</div>
      ${
        data.hits.length
          ? data.hits
              .map(
                (h) =>
                  `<div class="hit-advice"><strong>「${esc(h.word)}」×${h.count}</strong> — ${esc(h.reason)}<br /><em>纠偏建议：</em>${esc(h.fix)}</div>`
              )
              .join("")
          : `<div class="hit-advice" style="border-left-color:var(--pass)">通过 AI 广告腔安检，未检出常见空心死词。</div>`
      }
    `;
  }

  function initCriticRubric() {
    const rules = state.bootstrap?.red_team_rules || [];
    $("#redlineChecklist").innerHTML = rules
      .map(
        (r) => `
        <label class="redline-item">
          <input type="checkbox" data-rule-id="${esc(r.id)}" data-penalty="${r.penalty}" data-veto="${r.veto ? "1" : "0"}" />
          <span>
            <strong>${esc(r.id)} · ${esc(r.title)}</strong>（${r.veto ? "一票否决" : r.penalty + "分"}）
            <small>${esc(r.quote)}</small>
          </span>
        </label>`
      )
      .join("");

    const sliders = ["sSharp", "sBrand", "sAnti", "sCraft", "sRoi"];
    const recompute = () => {
      let base = 0;
      sliders.forEach((id) => {
        const val = Number($(`#${id}`).value);
        $(`#v${id.slice(1)}`).textContent = `${val} / 20`;
        base += val;
      });
      let penalty = 0;
      let vetoed = false;
      const triggered = [];
      $$("#redlineChecklist input:checked").forEach((chk) => {
        triggered.push(chk.dataset.ruleId);
        if (chk.dataset.veto === "1") vetoed = true;
        else penalty += Math.abs(Number(chk.dataset.penalty));
      });
      const finalScore = Math.max(0, base - Math.round(penalty * 0.5));
      const brandLow = Number($("#sBrand").value) < 14;
      const passed = !vetoed && !brandLow && finalScore >= 82;

      const box = $("#criticVerdictBox");
      box.className = `verdict-box ${passed ? "is-pass" : "is-reject"}`;
      box.innerHTML = `
        <div>
          <div class="verdict-stamp">${passed ? "✅ 红队放行（可提案）" : "❌ 打回重写（未过数英红线）"}</div>
          <div style="font-size:12.5px;margin-top:4px">
            ${
              vetoed || brandLow
                ? "触发「品牌不可替代性」一票否决（换竞品仍成立），必须强制更换算子重构。"
                : passed
                ? "五维得分达标且无致命红线，具备一线创意总监提案水准。"
                : `总分低于 82 分放行门槛${triggered.length ? `（触发红线：${triggered.join("、")}）` : ""}，请返回算子台换路线精修。`
            }
          </div>
        </div>
        <div class="verdict-score">${finalScore}<span style="font-size:14px"> / 100</span></div>
      `;
    };

    sliders.forEach((id) => $(`#${id}`).addEventListener("input", recompute));
    $$("#redlineChecklist input").forEach((c) => c.addEventListener("change", recompute));
    recompute();
  }

  const PROVIDER_PRESETS = {
    openai: { url: "https://api.openai.com/v1/chat/completions", model: "gpt-4o-mini" },
    deepseek: { url: "https://api.deepseek.com/v1/chat/completions", model: "deepseek-chat" },
    openrouter: { url: "https://openrouter.ai/api/v1/chat/completions", model: "google/gemini-2.5-pro" },
    siliconflow: { url: "https://api.siliconflow.cn/v1/chat/completions", model: "deepseek-ai/DeepSeek-V3" },
    gemini: { url: "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", model: "gemini-2.5-pro" },
  };

  let syncedModelsCache = [];

  function setConnStatus(kind, html) {
    const box = $("#connStatusBox");
    box.className = `conn-status is-${kind}`;
    box.innerHTML = html;
    box.classList.remove("is-hidden");
  }

  function updateMastheadEngineLabel() {
    const key = localStorage.getItem("hiccai_api_key") || "";
    const model = localStorage.getItem("hiccai_model") || "";
    const btn = $("#openSettingsBtn");
    if (key && model) {
      btn.textContent = `AI 引擎 · ${model.length > 18 ? model.slice(0, 18) + "…" : model}`;
    } else if (key) {
      btn.textContent = "AI 引擎 · 已配置";
    } else {
      btn.textContent = "AI 引擎配置";
    }
  }

  function renderSyncedModelsList(filterText = "") {
    const q = filterText.trim().toLowerCase();
    const list = q
      ? syncedModelsCache.filter((m) => m.id.toLowerCase().includes(q) || (m.owned_by || "").toLowerCase().includes(q))
      : syncedModelsCache;

    const dl = $("#syncedModelDatalist");
    dl.innerHTML = syncedModelsCache.map((m) => `<option value="${esc(m.id)}"></option>`).join("");

    const sel = $("#syncedModelSelect");
    const current = $("#cfgModel").value.trim();
    sel.innerHTML = list
      .map(
        (m) =>
          `<option value="${esc(m.id)}" ${m.id === current ? "selected" : ""}>${esc(m.id)}${m.owned_by ? "  (" + esc(m.owned_by) + ")" : ""}</option>`
      )
      .join("");
    $("#syncedModelsCount").textContent = `${list.length} / ${syncedModelsCache.length} 个`;
    $("#syncedModelsWrap").classList.toggle("is-hidden", syncedModelsCache.length === 0);
  }

  async function syncLatestModels() {
    const api_url = $("#cfgApiUrl").value.trim();
    const api_key = $("#cfgApiKey").value.trim();
    const btn = $("#syncModelsBtn");
    btn.disabled = true;
    btn.textContent = "同步中…";
    setConnStatus("info", "正在请求上游 <code>/models</code> 拉取最新可用模型列表…");
    try {
      const res = await fetch("/api/models", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ api_url, api_key }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "同步失败");

      syncedModelsCache = data.models || [];
      localStorage.setItem("hiccai_synced_models", JSON.stringify(syncedModelsCache));
      $("#modelFilterInput").value = "";
      renderSyncedModelsList("");

      if (syncedModelsCache.length > 0 && !$("#cfgModel").value.trim()) {
        $("#cfgModel").value = syncedModelsCache[0].id;
        renderSyncedModelsList("");
      }
      setConnStatus(
        "ok",
        `<strong>同步成功</strong>：已拉取 <strong>${data.count}</strong> 个最新模型（耗时 ${data.latency_ms}ms）<br />模型端点：<code>${esc(data.models_url)}</code>`
      );
      showToast(`已同步 ${data.count} 个最新模型`);
    } catch (err) {
      setConnStatus("err", `<strong>同步模型失败</strong><br />${esc(err.message)}`);
    } finally {
      btn.disabled = false;
      btn.textContent = "↻ 同步最新模型";
    }
  }

  async function testApiConnection() {
    const api_url = $("#cfgApiUrl").value.trim();
    const api_key = $("#cfgApiKey").value.trim();
    const model = $("#cfgModel").value.trim();
    const btn = $("#testConnBtn");
    btn.disabled = true;
    btn.textContent = "连接测试中…";
    setConnStatus("info", `正在向 <code>${esc(model || "(未填模型)")}</code> 发送极轻量连通探针…`);
    try {
      const res = await fetch("/api/test-connection", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ api_url, api_key, model }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "测试连接失败");
      setConnStatus(
        "ok",
        `<strong>✅ 连接通过</strong> · 模型 <code>${esc(data.model)}</code> · 实测延迟 <strong>${data.latency_ms}ms</strong><br />返回预览：<code>${esc(data.reply_preview)}</code>`
      );
      showToast(`连接正常 (${data.latency_ms}ms)`);
    } catch (err) {
      setConnStatus("err", `<strong>❌ 连接失败</strong><br />${esc(err.message)}`);
    } finally {
      btn.disabled = false;
      btn.textContent = "测试连接";
    }
  }

  // Settings drawer
  function openSettings() {
    $("#cfgApiUrl").value = localStorage.getItem("hiccai_api_url") || "https://api.openai.com/v1/chat/completions";
    $("#cfgModel").value = localStorage.getItem("hiccai_model") || "gpt-4o-mini";
    $("#cfgApiKey").value = localStorage.getItem("hiccai_api_key") || "";
    try {
      syncedModelsCache = JSON.parse(localStorage.getItem("hiccai_synced_models") || "[]");
    } catch {
      syncedModelsCache = [];
    }
    renderSyncedModelsList("");
    $("#connStatusBox").classList.add("is-hidden");
    $("#settingsOverlay").classList.remove("is-hidden");
    $("#settingsOverlay").setAttribute("aria-hidden", "false");
  }
  function closeSettings() {
    $("#settingsOverlay").classList.add("is-hidden");
    $("#settingsOverlay").setAttribute("aria-hidden", "true");
  }

  async function init() {
    const res = await fetch("/api/bootstrap");
    const data = await res.json();
    state.bootstrap = data;
    data.cases.forEach((c) => state.casesById.set(c.id, c));
    data.operators.forEach((o) => state.opsById.set(o.id, o));

    // Fill proof strip
    $("#bootstrapStrip").innerHTML = `
      <div class="proof-stat"><strong>${data.stats.total_cases}</strong><span>中外实证获奖案（本土 ${data.stats.domestic_cases} / 国际 ${data.stats.international_cases}）</span></div>
      <div class="proof-stat"><strong>${data.stats.total_operators}</strong><span>正交创意算子（100% 实证覆盖）</span></div>
      <div class="proof-stat"><strong>${data.stats.total_routes}</strong><span>异质碰撞路线（强制防同质化）</span></div>
      <div class="proof-stat"><strong>8 + 14</strong><span>数英评委红线 + AI 广告死词黑名单</span></div>
    `;

    // Populate operator select in Atlas
    const opSel = $("#atlasOperator");
    data.operators.forEach((o) => {
      const opt = document.createElement("option");
      opt.value = o.id;
      opt.textContent = `${o.id} ${o.name} (${o.case_count})`;
      opSel.appendChild(opt);
    });

    // Bind navigation
    $$(".nav-tab").forEach((tab) => {
      tab.addEventListener("click", () => switchView(tab.dataset.view));
    });

    // Bind presets
    $$("[data-preset]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const p = PRESETS[btn.dataset.preset];
        if (!p) return;
        $("#inputBrand").value = p.brand;
        $("#inputBrief").value = p.brief;
        $("#inputConstraints").value = p.constraints;
        $("#inputMedium").value = p.medium;
        $("#inputSeed").value = p.seed;
        runForgeSubmit();
      });
    });

    $("#rerollSeedBtn").addEventListener("click", () => {
      $("#inputSeed").value = "r" + Math.floor(100 + Math.random() * 900);
      if ($("#inputBrand").value.trim() || $("#inputBrief").value.trim()) {
        runForgeSubmit();
      }
    });

    $("#forgeForm").addEventListener("submit", runForgeSubmit);
    $("#loadDemoDeckBtn").addEventListener("click", loadVerifiedDemoDeck);
    $("#runAiBtn").addEventListener("click", runByokAiGenerate);

    $("#copyPromptBtn").addEventListener("click", async () => {
      const txt = $("#superPromptArea").value;
      if (!txt) return;
      await navigator.clipboard.writeText(txt);
      showToast("已复制完整 5 步工程 Prompt，可粘贴至任意大模型直出");
    });

    $("#sendToCriticBtn").addEventListener("click", () => {
      const raw = $("#aiOutputBody").dataset.rawText || "";
      $("#copyScanInput").value = raw;
      switchView("critic");
      runCopyScan();
    });

    // Atlas filters
    ["atlasSearch", "atlasRegion", "atlasMedium", "atlasOperator"].forEach((id) => {
      $(`#${id}`).addEventListener("input", renderAtlas);
      $(`#${id}`).addEventListener("change", renderAtlas);
    });
    renderAtlas();

    // Operator Lab
    renderOperators();
    $("#clearMixerBtn").addEventListener("click", () => {
      state.mixerOpIds = [];
      renderOperators();
    });
    $("#copyMixerBtn").addEventListener("click", async () => {
      if (!state.mixerOpIds.length) {
        showToast("请先至少勾选 1 个算子");
        return;
      }
      const ops = state.mixerOpIds.map((id) => state.opsById.get(id));
      const recipe = [
        "【hiccai-idea 自定义算子混搭配方】",
        ...ops.map((o) => `- ${o.id} ${o.name}：${o.definition}\n  强制自问：${o.prompt_q}`),
        "\n请将以上算子强行碰撞应用到我的商业 Brief 中，产出 1 条 15 字内大白话核心原点 + 可执行媒介落地稿，并过三派数英评委红队打分（≥82 分放行）。",
      ].join("\n");
      await navigator.clipboard.writeText(recipe);
      showToast("已复制自定义算子混搭配方 Prompt");
    });

    // Critic & Scanner
    $("#scanCopyBtn").addEventListener("click", runCopyScan);
    $("#fillSlopSampleBtn").addEventListener("click", () => {
      $("#copyScanInput").value =
        "2027年，李若桃以匠心致敬东方手作美学，赋能每一杯治愈系酸奶的温度感。我们不止于好喝，更是一场奔赴山海、双向奔赴的情绪价值体验，用重塑行业的态度开启无限可能，让每一份热爱都值得被看见！";
      runCopyScan();
    });
    initCriticRubric();

    // Drawers
    $("#closeDossierBtn").addEventListener("click", closeDossier);
    $("#dossierOverlay").addEventListener("click", (e) => { if (e.target === e.currentTarget) closeDossier(); });
    $("#openSettingsBtn").addEventListener("click", openSettings);
    $("#closeSettingsBtn").addEventListener("click", closeSettings);
    $("#settingsOverlay").addEventListener("click", (e) => { if (e.target === e.currentTarget) closeSettings(); });
    $("#saveSettingsBtn").addEventListener("click", () => {
      localStorage.setItem("hiccai_api_url", $("#cfgApiUrl").value.trim());
      localStorage.setItem("hiccai_model", $("#cfgModel").value.trim());
      localStorage.setItem("hiccai_api_key", $("#cfgApiKey").value.trim());
      updateMastheadEngineLabel();
      closeSettings();
      showToast("API 配置已保存至本地浏览器");
    });
    $("#syncModelsBtn").addEventListener("click", syncLatestModels);
    $("#testConnBtn").addEventListener("click", testApiConnection);
    $("#modelFilterInput").addEventListener("input", (e) => renderSyncedModelsList(e.target.value));
    $("#syncedModelSelect").addEventListener("change", (e) => {
      if (e.target.value) $("#cfgModel").value = e.target.value;
    });
    $$("[data-provider]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const p = PROVIDER_PRESETS[btn.dataset.provider];
        if (!p) return;
        $("#cfgApiUrl").value = p.url;
        $("#cfgModel").value = p.model;
        showToast(`已切换为 ${btn.textContent} 端点`);
      });
    });
    updateMastheadEngineLabel();
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") { closeDossier(); closeSettings(); }
    });
  }

  init().catch((err) => {
    console.error(err);
    showToast("初始化加载失败：" + err.message);
  });
})();
