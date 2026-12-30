import hashlib
from pathlib import Path

portal = Path(r"C:\Users\salma\OneDrive\سطح المكتب\DesktopHub\release_portal")
portal.mkdir(parents=True, exist_ok=True)
zip_path = portal / "DesktopHub-Windows.zip"
sha256 = hashlib.sha256(zip_path.read_bytes()).hexdigest() if zip_path.exists() else "غير متوفر"

html = f"""<!doctype html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>DesktopHub — Steam-Style Storefront</title>
  <style>
    :root {{
      --bg0: #0e141b;
      --bg1: #171a21;
      --bg2: #1b2838;
      --panel: #16202d;
      --border: #2a3f57;
      --accent: #66c0f4;
      --btn: #1a9fff;
      --btn2: #5c7e10;
      --text: #c7d5e0;
      --muted: #8f98a0;
    }}
    * {{ box-sizing: border-box; }}
    html {{ scroll-behavior: smooth; scroll-snap-type: y proximity; }}
    body {{
      margin: 0;
      font-family: "Segoe UI", Tahoma, sans-serif;
      color: var(--text);
      background: radial-gradient(circle at 50% 0%, #1d3249 0%, var(--bg0) 52%);
      min-height: 100vh;
    }}
    .topbar {{
      position: sticky; top: 0; z-index: 60;
      background: var(--bg1); border-bottom: 1px solid #0b0e13;
      padding: 10px 22px;
    }}
    .topbar-inner {{
      max-width: 1320px; margin: 0 auto;
      display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap;
    }}
    .logo {{ font-weight: 800; font-size: 20px; color: #fff; letter-spacing: .5px; }}
    .logo span {{ color: var(--accent); }}
    .nav {{ display: flex; gap: 6px; flex-wrap: wrap; }}
    .nav button {{
      background: transparent; color: var(--text); border: none;
      padding: 9px 14px; border-radius: 3px; cursor: pointer; font-weight: 600;
    }}
    .nav button.active, .nav button:hover {{ background: var(--bg2); color: #fff; }}

    .page-rail {{
      position: fixed; left: 14px; top: 50%; transform: translateY(-50%);
      z-index: 50; display: flex; flex-direction: column; gap: 8px;
    }}
    .rail-dot {{
      width: 10px; height: 10px; border-radius: 50%; border: 1px solid var(--accent);
      background: transparent; cursor: pointer; padding: 0;
    }}
    .rail-dot.active {{ background: var(--accent); }}

    .shell {{ max-width: 1320px; margin: 0 auto; padding: 20px; }}
    .snap-section {{ scroll-snap-align: start; margin-bottom: 28px; }}
    .view {{ display: none; }}
    .view.active {{ display: block; }}

    .store-layout {{ display: grid; grid-template-columns: 240px 1fr; gap: 20px; align-items: start; }}
    @media (max-width: 920px) {{ .store-layout {{ grid-template-columns: 1fr; }} .page-rail {{ display: none; }} }}

    .sidebar {{
      position: sticky; top: 68px;
      background: var(--panel); border: 1px solid var(--border); border-radius: 4px; padding: 14px;
    }}
    .sidebar h3 {{ margin: 0 0 10px; font-size: 13px; color: var(--accent); text-transform: uppercase; }}
    .side-btn {{
      display: block; width: 100%; text-align: right; background: transparent;
      color: var(--text); border: none; padding: 8px 10px; border-radius: 3px; cursor: pointer; font-size: 13px;
    }}
    .side-btn:hover, .side-btn.active {{ background: var(--bg2); color: #fff; }}

    .featured-banner {{
      display: grid; grid-template-columns: 1.5fr 1fr; background: #0d1520;
      border: 1px solid var(--border); box-shadow: 0 12px 30px rgba(0,0,0,.45); margin-bottom: 22px;
    }}
    @media (max-width: 820px) {{ .featured-banner {{ grid-template-columns: 1fr; }} }}
    .hero-img {{ min-height: 280px; background: #101b29 center/cover no-repeat; }}
    .hero-info {{ padding: 20px; display: flex; flex-direction: column; justify-content: space-between; gap: 12px; }}

    .search-bar {{
      display: flex; gap: 8px; flex-wrap: wrap;
      background: linear-gradient(90deg, #2a475e 0%, #1b2838 100%);
      padding: 10px; border-radius: 3px; margin-bottom: 16px;
    }}
    .search-bar input, .search-bar select {{
      background: #0e1621; color: #fff; border: 1px solid #121a24; padding: 9px 12px; border-radius: 2px;
    }}
    .search-bar input {{ flex: 1; min-width: 220px; }}

    .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(245px, 1fr)); gap: 14px; }}
    .card {{
      background: var(--panel); border: 1px solid #101822; border-radius: 3px;
      overflow: hidden; display: flex; flex-direction: column; transition: transform .15s, border-color .15s;
    }}
    .card:hover {{ transform: translateY(-2px); border-color: var(--accent); }}
    .thumb {{ height: 126px; background: #0d1520 center/cover no-repeat; position: relative; cursor: pointer; }}
    .tag {{
      position: absolute; bottom: 6px; right: 6px;
      background: rgba(14,20,27,.88); color: var(--accent); padding: 2px 7px; font-size: 11px; border-radius: 2px;
    }}
    .card-body {{ padding: 11px; display: flex; flex-direction: column; gap: 6px; flex: 1; }}
    .title {{ margin: 0; font-size: 14px; color: #fff; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
    .meta {{ font-size: 12px; color: var(--muted); }}
    .foot {{ margin-top: auto; display: flex; justify-content: space-between; align-items: center; gap: 6px; }}
    .price {{ background: #4c6b22; color: #beee11; padding: 3px 7px; font-size: 12px; font-weight: 700; border-radius: 2px; }}

    .btn {{ background: var(--btn); color: #fff; border: none; padding: 7px 12px; border-radius: 2px; cursor: pointer; font-weight: 600; font-size: 12px; text-decoration: none; }}
    .btn-green {{ background: var(--btn2); color: #d2f481; }}
    .btn-ghost {{ background: #2a3f57; color: #dce7f2; }}

    .pager {{ display: flex; gap: 8px; align-items: center; flex-wrap: wrap; margin-top: 16px; }}
    .modal-bg {{ position: fixed; inset: 0; background: rgba(0,0,0,.78); display: none; align-items: center; justify-content: center; padding: 16px; z-index: 90; }}
    .modal-bg.open {{ display: flex; }}
    .modal {{ width: 100%; max-width: 640px; background: var(--panel); border: 1px solid var(--accent); border-radius: 4px; overflow: hidden; }}
    .modal-img {{ height: 260px; background: #0d1520 center/cover no-repeat; }}
    .modal-body {{ padding: 18px; }}
    .form-box {{ max-width: 720px; background: var(--panel); border: 1px solid var(--border); padding: 20px; border-radius: 4px; }}
    .row {{ display: flex; flex-direction: column; gap: 5px; margin-bottom: 12px; }}
    .row input, .row select, .row textarea {{ background: #0e1621; color: #fff; border: 1px solid var(--border); padding: 9px 11px; border-radius: 2px; }}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <div class="logo">DESKTOP<span>HUB</span></div>
      <nav class="nav">
        <button class="active" onclick="switchView('store',0,this)">المتجر</button>
        <button onclick="switchView('library',1,this)">المكتبة (<span id="libCount">0</span>)</button>
        <button onclick="switchView('add',2,this)">إضافة من ستور</button>
        <button onclick="switchView('download',3,this)">التحميل</button>
      </nav>
    </div>
  </header>

  <div class="page-rail" aria-label="تنقل الصفحات">
    <button class="rail-dot active" title="المتجر" onclick="switchView('store',0)"></button>
    <button class="rail-dot" title="المكتبة" onclick="switchView('library',1)"></button>
    <button class="rail-dot" title="إضافة" onclick="switchView('add',2)"></button>
    <button class="rail-dot" title="التحميل" onclick="switchView('download',3)"></button>
  </div>

  <main class="shell">
    <section id="view-store" class="view active">
      <div class="store-layout">
        <aside class="sidebar">
          <h3>المنصات والتصنيفات</h3>
          <button class="side-btn active" onclick="setStoreFilter('all', this)">الكل</button>
          <button class="side-btn" onclick="setStoreFilter('Steam', this)">Steam</button>
          <button class="side-btn" onclick="setStoreFilter('Epic', this)">Epic Games</button>
          <button class="side-btn" onclick="setStoreFilter('GOG', this)">GOG</button>
          <hr style="border-color:var(--border);margin:12px 0;">
          <div id="catalogStats" class="meta">جاري فحص الكتالوج...</div>
        </aside>

        <div>
          <div class="snap-section featured-banner">
            <div id="heroCover" class="hero-img" style="background-image:url('https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/578080/header.jpg')"></div>
            <div class="hero-info">
              <div>
                <div class="meta" style="color:var(--accent)">مميز اليوم • واجهة Steam</div>
                <h1 id="heroTitle" style="margin:6px 0;color:#fff;font-size:24px;">PUBG: BATTLEGROUNDS</h1>
                <p id="heroDesc" class="meta" style="line-height:1.6;">تصفح كتالوجًا حقيقيًا من Steam وGOG وEpic، مع الصور والأسعار الرسمية، وأضف الألعاب إلى مكتبتك.</p>
              </div>
              <div style="display:flex;gap:8px;flex-wrap:wrap;">
                <a class="btn btn-green" href="./DesktopHub-Windows.zip" download>تحميل DesktopHub</a>
                <button class="btn btn-ghost" onclick="cycleHero()">العنوان التالي</button>
              </div>
            </div>
          </div>

          <div class="search-bar">
            <input id="q" type="search" placeholder="ابحث عن لعبة أو أداة (مثال: PUBG, CS2, Game #00001)..." oninput="renderStore()" />
            <select id="partSel" onchange="loadPart(this.value)"></select>
            <button class="btn" onclick="loadNextPart()">الجزء التالي</button>
          </div>

          <div id="storeGrid" class="grid snap-section"></div>
          <div class="pager">
            <button class="btn btn-ghost" onclick="prevPage()">السابق</button>
            <span id="pageInfo" class="meta">صفحة 1</span>
            <button class="btn btn-ghost" onclick="nextPage()">التالي</button>
          </div>
        </div>
      </div>
    </section>

    <section id="view-library" class="view">
      <h2 style="margin-top:0;color:#fff;">مكتبتي</h2>
      <div id="libGrid" class="grid"></div>
    </section>

    <section id="view-add" class="view">
      <div class="form-box">
        <h2 style="margin-top:0;color:#fff;">إضافة لعبة من صفحة الستور</h2>
        <form onsubmit="addItem(event)">
          <div class="row"><label>اسم اللعبة</label><input id="fTitle" required placeholder="مثال: Cyberpunk 2077" /></div>
          <div class="row"><label>Steam AppID (اختياري لجلب الغلاف تلقائياً)</label><input id="fAppId" placeholder="مثال: 1091500" /></div>
          <div class="row"><label>رابط صورة الغلاف (اختياري)</label><input id="fImg" type="url" placeholder="https://..." /></div>
          <div class="row"><label>رابط صفحة الستور</label><input id="fUrl" type="url" required placeholder="https://store.steampowered.com/app/..." /></div>
          <div class="row"><label>السعر</label><input id="fPrice" placeholder="مجاني أو $29.99" /></div>
          <div class="row"><label>الوصف</label><textarea id="fDesc" rows="3"></textarea></div>
          <button class="btn btn-green" type="submit">حفظ في المتجر والمكتبة</button>
        </form>
      </div>
    </section>

    <section id="view-download" class="view">
      <div class="form-box">
        <h2 style="margin-top:0;color:#fff;">حزمة DesktopHub لنظام Windows</h2>
        <p class="meta">SHA-256: <code style="color:var(--accent)">{sha256}</code></p>
        <a class="btn btn-green" href="./DesktopHub-Windows.zip" download>تحميل DesktopHub-Windows.zip</a>
      </div>
    </section>
  </main>

  <div id="modalBg" class="modal-bg" onclick="closeModal()">
    <div class="modal" onclick="event.stopPropagation()">
      <div id="mImg" class="modal-img"></div>
      <div class="modal-body">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;">
          <h2 id="mTitle" style="margin:0;color:#fff;"></h2>
          <span id="mPrice" class="price"></span>
        </div>
        <p id="mDesc" class="meta" style="line-height:1.6;"></p>
        <div style="display:flex;gap:8px;flex-wrap:wrap;">
          <a id="mUrl" class="btn btn-green" target="_blank" rel="noopener noreferrer">فتح صفحة الستور</a>
          <button id="mLibBtn" class="btn"></button>
          <button class="btn btn-ghost" onclick="closeModal()">إغلاق</button>
        </div>
      </div>
    </div>
  </div>

  <script>
    const FEATURED = [
      {{ id:"pubg", title:"PUBG: BATTLEGROUNDS", store:"Steam", price:"مجاني", desc:"باتل رويال تنافسية على Steam.", url:"https://store.steampowered.com/app/578080/", image:"https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/578080/header.jpg" }},
      {{ id:"cs2", title:"Counter-Strike 2", store:"Steam", price:"مجاني", desc:"تصويب تكتيكي على Steam.", url:"https://store.steampowered.com/app/730/", image:"https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/730/header.jpg" }},
      {{ id:"dota2", title:"Dota 2", store:"Steam", price:"مجاني", desc:"MOBA عالمية على Steam.", url:"https://store.steampowered.com/app/570/", image:"https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/570/header.jpg" }}
    ];
    let heroIdx = 0, catalogIndex = null, chunk = [], partNum = 1, page = 1, storeFilter = "all";
    const PAGE_SIZE = 24;
    const custom = JSON.parse(localStorage.getItem("dh_custom") || "[]");
    let lib = JSON.parse(localStorage.getItem("dh_lib") || "[]");

    function coverFor(item) {{
      if (item.image) return item.image;
      if (item.steam_appid) return `https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/${{item.steam_appid}}/header.jpg`;
      const svg = encodeURIComponent(`<svg xmlns='http://www.w3.org/2000/svg' width='460' height='215'><defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'><stop offset='0%' stop-color='#1b2838'/><stop offset='100%' stop-color='#0e141b'/></linearGradient></defs><rect width='460' height='215' fill='url(%23g)'/><text x='50%' y='50%' dominant-baseline='middle' text-anchor='middle' fill='#66c0f4' font-family='Segoe UI,Arial' font-size='22'>${{(item.store||"DesktopHub")}}</text></svg>`);
      return `data:image/svg+xml,${{svg}}`;
    }}

    function save() {{
      localStorage.setItem("dh_custom", JSON.stringify(custom));
      localStorage.setItem("dh_lib", JSON.stringify(lib));
      document.getElementById("libCount").textContent = lib.length;
    }}

    function switchView(name, idx, btn) {{
      document.querySelectorAll(".view").forEach(v => v.classList.remove("active"));
      document.getElementById("view-" + name).classList.add("active");
      document.querySelectorAll(".nav button").forEach((b,i) => b.classList.toggle("active", i===idx));
      document.querySelectorAll(".rail-dot").forEach((d,i) => d.classList.toggle("active", i===idx));
      if (name === "library") renderLib();
      window.scrollTo({{ top: 0, behavior: "smooth" }});
    }}

    function cycleHero() {{
      heroIdx = (heroIdx + 1) % FEATURED.length;
      const f = FEATURED[heroIdx];
      heroTitle.textContent = f.title;
      heroDesc.textContent = f.desc;
      heroCover.style.backgroundImage = `url('${{f.image}}')`;
    }}

    function setStoreFilter(store, btn) {{
      storeFilter = store; page = 1;
      document.querySelectorAll(".side-btn").forEach(b => b.classList.remove("active"));
      if (btn) btn.classList.add("active");
      renderStore();
    }}

    function allItems() {{ return [...custom, ...FEATURED, ...chunk]; }}

    function cardHTML(item, inLib=false) {{
      const img = coverFor(item);
      const inL = lib.includes(item.id);
      return `<article class="card">
        <div class="thumb" style="background-image:url('${{img}}')" onclick="openModal('${{item.id}}')">
          <span class="tag">${{item.store || "Hub"}}</span>
        </div>
        <div class="card-body">
          <h3 class="title">${{item.title}}</h3>
          <div class="meta">${{item.genre || "كتالوج"}}</div>
          <div class="foot">
            <span class="price">${{item.price || "مجاني"}}</span>
            <div style="display:flex;gap:5px;">
              <button class="btn" onclick="openModal('${{item.id}}')">عرض</button>
              <button class="btn btn-ghost" onclick="toggleLib('${{item.id}}')">${{inLib ? "إزالة" : (inL ? "في المكتبة" : "+")}}</button>
            </div>
          </div>
        </div>
      </article>`;
    }}

    function renderStore() {{
      const qVal = (q.value || "").trim().toLowerCase();
      const filtered = allItems().filter(x =>
        (storeFilter === "all" || (x.store || "").toLowerCase() === storeFilter.toLowerCase()) &&
        (!qVal || x.title.toLowerCase().includes(qVal) || (x.desc||"").toLowerCase().includes(qVal))
      );
      const pages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
      page = Math.min(page, pages);
      const slice = filtered.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);
      storeGrid.innerHTML = slice.map(x => cardHTML(x)).join("") || "<p class='meta'>لا توجد نتائج.</p>";
      pageInfo.textContent = `صفحة ${{page}} من ${{pages}} (${{filtered.length}} نتيجة في الجزء الحالي)`;
    }}

    function prevPage() {{ if (page > 1) {{ page--; renderStore(); }} }}
    function nextPage() {{ page++; renderStore(); }}

    function renderLib() {{
      const items = allItems().filter(x => lib.includes(x.id));
      libGrid.innerHTML = items.length ? items.map(x => cardHTML(x, true)).join("") : "<p class='meta'>المكتبة فارغة.</p>";
    }}

    function toggleLib(id) {{
      lib = lib.includes(id) ? lib.filter(x => x !== id) : [...lib, id];
      save(); renderStore(); renderLib();
    }}

    function addItem(e) {{
      e.preventDefault();
      const item = {{
        id: "c_" + Date.now(),
        title: fTitle.value.trim(),
        steam_appid: fAppId.value.trim(),
        image: fImg.value.trim(),
        url: fUrl.value.trim(),
        price: fPrice.value.trim() || "رابط خارجي",
        desc: fDesc.value.trim(),
        store: fAppId.value.trim() ? "Steam" : "Custom"
      }};
      custom.unshift(item);
      lib.push(item.id);
      save(); e.target.reset(); switchView("library", 1);
    }}

    function openModal(id) {{
      const item = allItems().find(x => x.id === id);
      if (!item) return;
      mTitle.textContent = item.title;
      mPrice.textContent = item.price || "";
      mDesc.textContent = item.desc || "";
      mUrl.href = item.url || "#";
      mImg.style.backgroundImage = `url('${{coverFor(item)}}')`;
      mLibBtn.textContent = lib.includes(id) ? "إزالة من المكتبة" : "إضافة للمكتبة";
      mLibBtn.onclick = () => {{ toggleLib(id); openModal(id); }};
      modalBg.classList.add("open");
    }}
    function closeModal() {{ modalBg.classList.remove("open"); }}

    async function initCatalog() {{
      try {{
        const r = await fetch("./catalog_index.json", {{ cache: "no-store" }});
        if (!r.ok) return renderStore();
        catalogIndex = await r.json();
        catalogStats.textContent = `الإجمالي: ${{catalogIndex.total_items.toLocaleString()}} عنوان عبر ${{catalogIndex.total_chunks}} جزء`;
        partSel.innerHTML = catalogIndex.parts.map(p => `<option value="${{p.part}}">الجزء ${{p.part}} / ${{catalogIndex.total_chunks}}</option>`).join("");
        await loadPart(1);
      }} catch (_) {{ renderStore(); }}
    }}

    async function loadPart(num) {{
      if (!catalogIndex) return;
      const p = catalogIndex.parts.find(x => x.part === Number(num)) || catalogIndex.parts[0];
      partNum = p.part; partSel.value = String(partNum); page = 1;
      const r = await fetch(p.file, {{ cache: "no-store" }});
      chunk = r.ok ? await r.json() : [];
      renderStore();
    }}

    function loadNextPart() {{
      if (!catalogIndex) return;
      loadPart(partNum < catalogIndex.total_chunks ? partNum + 1 : 1);
    }}

    window.addEventListener("keydown", e => {{
      if (e.key === "PageDown") {{ e.preventDefault(); nextPage(); }}
      if (e.key === "PageUp") {{ e.preventDefault(); prevPage(); }}
    }});

    save(); initCatalog();
  </script>
</body>
</html>
"""
(portal / "index.html").write_text(html, encoding="utf-8")
print("BUILT_STEAM_UI:", portal / "index.html")