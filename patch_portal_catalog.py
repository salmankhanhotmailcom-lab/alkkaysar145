from pathlib import Path

portal = Path(r"C:\Users\salma\OneDrive\سطح المكتب\DesktopHub\release_portal")
idx_path = portal / "index.html"
html = idx_path.read_text(encoding="utf-8")

catalog_ui = """
      <div class="toolbar" style="margin-top:18px;">
        <select id="partSelect" onchange="loadPart(this.value)">
          <option value="">تحميل جزء من الكتالوج (50,000 لعبة)</option>
        </select>
        <button class="btn btn-sec" onclick="loadNextPart()">الجزء التالي</button>
        <span id="catalogMeta" style="color:var(--muted);font-size:13px;"></span>
      </div>
"""

if 'id="partSelect"' not in html:
    html = html.replace('<div id="storeGrid" class="grid"></div>', catalog_ui + '\n      <div id="storeGrid" class="grid"></div>')

catalog_js = """
    let catalogIndex = null;
    let catalogChunk = [];
    let currentPart = 0;

    async function initCatalog() {
      try {
        const res = await fetch("./catalog_index.json", { cache: "no-store" });
        if (!res.ok) return;
        catalogIndex = await res.json();
        const sel = document.getElementById("partSelect");
        if (!sel) return;
        sel.innerHTML = catalogIndex.parts.map(p =>
          `<option value="${p.part}">الجزء ${p.part} / ${catalogIndex.total_chunks} (${p.count} لعبة)</option>`
        ).join("");
        document.getElementById("catalogMeta").textContent = `إجمالي الكتالوج: ${catalogIndex.total_items.toLocaleString()} لعبة`;
        await loadPart(1);
      } catch (_) {}
    }

    async function loadPart(partNum) {
      if (!catalogIndex) return;
      const num = Number(partNum) || 1;
      const partObj = catalogIndex.parts.find(p => p.part === num) || catalogIndex.parts[0];
      if (!partObj) return;
      currentPart = partObj.part;
      const sel = document.getElementById("partSelect");
      if (sel) sel.value = String(currentPart);
      const res = await fetch(partObj.file, { cache: "no-store" });
      if (!res.ok) return;
      catalogChunk = await res.json();
      renderStore();
    }

    async function loadNextPart() {
      if (!catalogIndex) return;
      const next = currentPart < catalogIndex.total_chunks ? currentPart + 1 : 1;
      await loadPart(next);
    }
"""

if "async function initCatalog()" not in html:
    html = html.replace("const all = () => [...custom, ...DEFAULTS];",
                        "const all = () => [...custom, ...catalogChunk, ...DEFAULTS];\n" + catalog_js)
    html = html.replace("save(); renderHome();", "save(); renderHome(); initCatalog();")

idx_path.write_text(html, encoding="utf-8")
print("PATCHED:", idx_path)