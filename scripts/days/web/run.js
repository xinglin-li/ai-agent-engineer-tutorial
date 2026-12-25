// "Run" on the code cells of a day. The code is executed by worker.js, inside the reader's own browser. Each language of the page is
// a notebook of its own. A cell runs after all cells above it, as in a notebook that is read from top to bottom.
(() => {
  const setup = document.getElementById("run");
  if (!setup || location.protocol === "file:") return; // a page opened from a folder may not start Python
  const plan = JSON.parse(setup.textContent);
  const root = new URL("../../", location.href).href;
  const say = {
    en: { run: "Run", again: "Run again", stop: "Stop", reset: "Undo my changes", start: "Python is starting inside this page. Once, about ten seconds …", above: (n, of) => `first the cells above: ${n} of ${of} …`,
      busy: "running …", fresh: (s) => `just calculated in your browser, ${s} s`, stopped: "Stopped. The next click starts Python again.", broken: "Python could not start here: ", colab: "in Google Colab it runs" },
    zh: { run: "运行", again: "再运行", stop: "停下", reset: "撤销我的改动", start: "正在这个页面里启动 Python，只有第一次要等，大约十秒……", above: (n, of) => `先运行上面的格子：第 ${n} 格，共 ${of} 格……`,
      busy: "正在运行……", fresh: (s) => `刚刚在你的浏览器里算出来的，${s} 秒`, stopped: "已停下。再点一次会重新启动 Python。", broken: "Python 没能在这里启动：", colab: "可以改到 Google Colab 里运行" },
  };
  const dots = { "🟢": "good", "🔴": "bad", "🟡": "look", "🔵": "other" };

  class Notebook {
    constructor(article, words) {
      this.words = words;
      this.cells = [...article.querySelectorAll(".cell[data-cell]")].map((box) => new Cell(box, this));
      this.waiting = new Map();
      this.queue = Promise.resolve();
    }
    ask(message) {
      const id = Math.random();
      return new Promise((answer) => { this.waiting.set(id, answer); this.worker.postMessage({ ...message, id }); });
    }
    start() {
      this.worker = new Worker(new URL("scripts/days/web/worker.js", root), { type: "module" });
      this.worker.onmessage = ({ data }) => {
        if (data.type === "out") this.now?.add(data.kind, data.text);
        else { this.waiting.get(data.id)?.(data); this.waiting.delete(data.id); }
      };
      this.worker.onerror = (event) => { for (const answer of this.waiting.values()) answer({ type: "broken", text: event.message || "worker" }); this.waiting.clear(); };
      return this.ask({ type: "start", root, ...plan });
    }
    stop(note) {
      this.worker?.terminate();
      this.worker = this.ready = undefined;
      for (const answer of this.waiting.values()) answer({ type: "stopped" });
      this.waiting.clear();
      this.cells.forEach((cell) => { cell.done = false; });
      if (note) this.now?.state(note);
    }
    run(cell) { this.queue = this.queue.then(() => this.really(cell)); return this.queue; }
    async really(wanted) {
      const w = this.words, before = this.cells.filter((c) => c.number < wanted.number && !c.done && !c.skip);
      wanted.busy(true);
      if (!this.worker) {
        wanted.state(w.start);
        const answer = await this.start();
        if (answer.type !== "done") { this.stop(); wanted.busy(false); if (answer.type === "broken") wanted.state(w.broken + answer.text, true); return; }
      }
      for (const [k, cell] of [...before, wanted].entries()) {
        wanted.state(cell === wanted ? w.busy : w.above(k + 1, before.length));
        this.now = cell === wanted ? cell : undefined; // what the cells above print stays as it is
        if (cell === wanted) cell.clear();
        const began = performance.now(), answer = await this.ask({ type: "run", code: cell.code() });
        if (answer.type !== "done") { wanted.busy(false); wanted.state(answer.type === "stopped" ? w.stopped : answer.text, answer.type === "broken"); return; }
        cell.done = true;
        if (cell === wanted) cell.state(w.fresh(((performance.now() - began) / 1000).toFixed(1)));
      }
      wanted.busy(false);
    }
  }

  class Cell {
    constructor(box, notebook) {
      Object.assign(this, { box, notebook, number: +box.dataset.cell, pre: box.querySelector("pre"), skip: box.dataset.cell in plan.skip });
      if (this.skip) return;
      const w = notebook.words, bar = box.querySelector(".tools");
      this.original = this.pre.innerHTML;
      this.button = Object.assign(document.createElement("button"), { className: "play", textContent: w.run, onclick: () => (this.working ? notebook.stop() : notebook.run(this)) });
      this.undo = Object.assign(document.createElement("button"), { textContent: w.reset, hidden: true, onclick: () => { this.pre.innerHTML = this.original; this.undo.hidden = true; } });
      this.note = Object.assign(document.createElement("span"), { className: "note" });
      bar.prepend(this.button, this.undo, this.note);
      this.pre.contentEditable = "plaintext-only";
      if (this.pre.contentEditable !== "plaintext-only") this.pre.contentEditable = "true";
      Object.assign(this.pre, { spellcheck: false, autocapitalize: "off" });
      this.pre.oninput = () => { this.undo.hidden = false; this.done = false; };
      this.pre.onkeydown = (event) => {
        if (event.key === "Enter" && (event.shiftKey || event.ctrlKey || event.metaKey)) { event.preventDefault(); notebook.run(this); }
        else if (event.key === "Enter") { event.preventDefault(); this.type("\n" + (/(^|\n)([ ]*)[^\n]*$/.exec(this.left())?.[2] ?? "")); }
        else if (event.key === "Tab" && !event.shiftKey) { event.preventDefault(); this.type("    "); }
        event.stopPropagation(); // the arrow keys belong to the text, not to the page
      };
    }
    type(text) { document.execCommand("insertText", false, text); }
    left() { // the text in front of the cursor
      const at = getSelection().getRangeAt(0).cloneRange();
      at.setStart(this.pre, 0);
      return at.toString();
    }
    code() { return this.pre.innerText.replace(/\u00a0/g, " "); }
    busy(on) { this.working = on; this.button.textContent = on ? this.notebook.words.stop : this.notebook.words.again; this.box.classList.toggle("busy", on); }
    state(text, wrong) { this.note.textContent = text; this.note.classList.toggle("wrong", !!wrong); }
    clear() { this.box.querySelector(".out")?.remove(); this.out = this.text = undefined; }
    add(kind, text) {
      this.out ??= this.box.appendChild(Object.assign(document.createElement("div"), { className: "out" }));
      if (kind === "html") { // as daypages.py shows the saved tables: without their own style, and the colored circles as small dots
        const part = document.createElement("div");
        part.className = "scroll";
        part.innerHTML = text;
        part.querySelectorAll("style, script").forEach((e) => e.remove());
        part.querySelectorAll("*").forEach((e) => ["style", "border", "class"].forEach((name) => e.removeAttribute(name)));
        part.querySelectorAll("td").forEach((cell) => { const color = dots[cell.textContent]; if (color) cell.innerHTML = `<span class="dot ${color}"></span>`; });
        this.out.append(part);
        this.text = undefined;
        return;
      }
      if (!this.text || kind === "error") { this.text = document.createElement("pre"); this.text.className = kind === "error" ? "wrong" : ""; this.out.append(this.text); }
      this.text.append(text);
    }
  }

  document.querySelectorAll("main article[lang]").forEach((article) => { const zh = article.lang.startsWith("zh"); article.notebook = new Notebook(article, zh ? say.zh : say.en); });
  document.documentElement.classList.add("runs");
})();
