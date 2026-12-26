(function () {
  "use strict";

  const API_SOLVE = "/api/solve";
  const API_PHOTO = "/api/solve-photo";
  const API_STATUS = "/api/vision-status";
  const MOCK_URL = "mock_solve.json";
  const MAX_FILE_BYTES = 5 * 1024 * 1024;
  const KEY_STORAGE = "mathsteps.visionKey";

  const $ = (id) => document.getElementById(id);
  const visionKeyInput = $("vision-key");
  const photoInput = $("photo-input");
  const photoPreviewWrap = $("photo-preview-wrap");
  const photoPreview = $("photo-preview");
  const photoBtn = $("photo-btn");
  const fileName = $("file-name");
  const exprInput = $("expression");
  const solveBtn = $("solve-btn");
  const errorBox = $("error-box");
  const emptyState = $("empty-state");
  const loadingState = $("loading-state");
  const resultContent = $("result-content");
  const answerNormalized = $("answer-normalized");
  const answerResult = $("answer-result");
  const copyBtn = $("copy-answer");
  const stepsList = $("steps-list");
  const stepsEmpty = $("steps-empty");
  const graphTab = $("graph-tab");
  const graphPlot = $("graph-plot");
  const graphReason = $("graph-reason");
  const graphReset = $("graph-reset");

  let mode = "solve";
  let currentFile = null;
  let graphInstance = null;
  let lastGraphData = null;
  let currentDomain = { xmin: -10, xmax: 10 };

  // Ключ живёт только в этой вкладке: sessionStorage, не localStorage,
  // и никогда не уходит в наш бэкенд иначе как заголовком X-Vision-Key.
  function loadKey() {
    try {
      return sessionStorage.getItem(KEY_STORAGE) || "";
    } catch (_) {
      return "";
    }
  }

  function saveKey(value) {
    try {
      if (value) sessionStorage.setItem(KEY_STORAGE, value);
      else sessionStorage.removeItem(KEY_STORAGE);
    } catch (_) { /* приватный режим — просто не запоминаем */ }
  }

  visionKeyInput.value = loadKey();
  visionKeyInput.addEventListener("input", () => saveKey(visionKeyInput.value.trim()));

  function visionKey() {
    return visionKeyInput.value.trim();
  }

  function setMode(next) {
    mode = next;
    document.querySelectorAll(".mode-btn").forEach((b) =>
      b.classList.toggle("active", b.dataset.mode === next)
    );
  }

  function show(el) { el.classList.remove("hidden"); }
  function hide(el) { el.classList.add("hidden"); }

  function showError(msg) {
    errorBox.textContent = msg;
    show(errorBox);
  }
  function clearError() {
    errorBox.textContent = "";
    hide(errorBox);
  }

  function setLoading(on) {
    if (on) {
      hide(emptyState);
      hide(resultContent);
      show(loadingState);
      solveBtn.disabled = true;
      solveBtn.textContent = "Решаем…";
    } else {
      hide(loadingState);
      solveBtn.disabled = false;
      solveBtn.textContent = "Решить";
    }
  }

  function renderLatex(el, latex) {
    if (window.katex) {
      try { katex.render(latex, el, { throwOnError: false }); return; }
      catch (_) { /* fallback ниже */ }
    }
    el.textContent = latex;
  }

  async function fetchMock() {
    const res = await fetch(MOCK_URL);
    if (!res.ok) {
      throw { error: { code: "INTERNAL", message: "mock недоступен" } };
    }
    const data = await res.json();
    data.warnings = (data.warnings || []).concat([
      "Бэкенд недоступен — показан демонстрационный ответ."
    ]);
    return data;
  }

  document.querySelectorAll(".tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      if (tab.disabled) return;
      document.querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
      document.querySelectorAll(".tab-pane").forEach((p) => p.classList.remove("active"));
      tab.classList.add("active");
      const pane = document.getElementById("tab-" + tab.dataset.tab);
      if (pane) pane.classList.add("active");
    });
  });

  document.querySelectorAll(".mode-btn").forEach((btn) => {
    btn.addEventListener("click", () => setMode(btn.dataset.mode));
  });

  document.querySelectorAll(".example").forEach((btn) => {
    btn.addEventListener("click", () => {
      exprInput.value = btn.dataset.expr;
      exprInput.focus();
    });
  });

  photoInput.addEventListener("change", () => {
    clearError();
    const file = photoInput.files && photoInput.files[0];
    currentFile = null;
    photoBtn.disabled = true;
    fileName.textContent = file ? file.name : "Файл не выбран";

    if (!file) {
      hide(photoPreviewWrap);
      return;
    }

    if (file.size > MAX_FILE_BYTES) {
      showError("Файл слишком большой. Максимум 5 МБ.");
      photoInput.value = "";
      fileName.textContent = "Файл не выбран";
      hide(photoPreviewWrap);
      return;
    }
    const okTypes = ["image/jpeg", "image/png", "image/webp"];
    if (!okTypes.includes(file.type)) {
      showError("Нужен JPEG, PNG или WEBP.");
      photoInput.value = "";
      fileName.textContent = "Файл не выбран";
      hide(photoPreviewWrap);
      return;
    }
    currentFile = file;
    fileName.textContent = file.name;
    photoBtn.disabled = false;
    photoPreview.src = URL.createObjectURL(file);
    show(photoPreviewWrap);
  });

  photoBtn.addEventListener("click", async () => {
    if (!currentFile) return;
    clearError();
    setLoading(true);

    const headers = {};
    const key = visionKey();
    if (key) headers["X-Vision-Key"] = key;

    try {
      const fd = new FormData();
      fd.append("file", currentFile);
      fd.append("mode", mode);
      let data;
      try {
        const res = await fetch(API_PHOTO, { method: "POST", body: fd, headers });
        data = await res.json().catch(() => ({}));
        if (!res.ok) throw data;
      } catch (err) {
        if (err instanceof TypeError) data = await fetchMock();
        else throw err;
      }
      handleSuccess(data);
    } catch (err) {
      const code = err && err.error && err.error.code;
      if (code === "VISION_UNAVAILABLE" && !key) {
        showError("Введите API-ключ распознавания, чтобы работать с фото. Ручной ввод работает и без ключа.");
        visionKeyInput.focus();
      } else {
        showError(messageFor(err));
      }
      setLoading(false);
    }
  });

  solveBtn.addEventListener("click", async () => {
    const expression = exprInput.value.trim();
    if (!expression) {
      showError("Введите выражение.");
      return;
    }
    if (expression.length > 300) {
      showError("Выражение слишком длинное (максимум 300 символов).");
      return;
    }
    clearError();
    setLoading(true);

    try {
      const data = await postSolve({ expression, mode });
      handleSuccess(data);
    } catch (err) {
      showError(messageFor(err));
      setLoading(false);
    }
  });

  async function postSolve(payload) {
    try {
      const res = await fetch(API_SOLVE, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw data;
      return data;
    } catch (err) {
      if (err instanceof TypeError) return await fetchMock();
      throw err;
    }
  }

  function messageFor(err) {
    const code = err && err.error && err.error.code;
    const serverMsg = err && err.error && err.error.message;
    if (code && serverMsg) return serverMsg;

    const map = {
      BAD_REQUEST: "Проверьте запрос.",
      PARSE_ERROR: "Не удалось разобрать выражение. Проверьте запись.",
      UNSUPPORTED: "Этот тип пока не поддерживается. Доступны полиномы с одной х.",
      TOO_COMPLEX: "Выражение слишком сложное.",
      IMAGE_TOO_LARGE: "Файл слишком большой. Максимум 5 МБ.",
      BAD_IMAGE: "Нужен JPEG, PNG или WEBP.",
      INTERNAL: "Попробуйте ещё раз.",
      VISION_UNAVAILABLE: "Распознавание недоступно: проверьте API-ключ и выбранную модель.",
    };
    if (code && map[code]) return map[code];

    if (err instanceof TypeError) {
      return "Сервер недоступен. Проверьте, что backend запущен.";
    }
    return "Сервер вернул неожиданный ответ. Попробуйте ещё раз.";
  }

  copyBtn && copyBtn.addEventListener("click", async () => {
    const text = (answerResult.textContent || "").trim();
    if (!text) return;
    try {
      await navigator.clipboard.writeText(text);
      const old = copyBtn.textContent;
      copyBtn.textContent = "Скопировано";
      setTimeout(() => { copyBtn.textContent = old; }, 1500);
    } catch (_) {
      showError("Не удалось скопировать. Выделите ответ вручную.");
    }
  });

  function handleSuccess(data) {
    setLoading(false);
    hide(emptyState);
    show(resultContent);

    answerNormalized.textContent = data.normalized || data.expression || "";
    answerResult.innerHTML = "";
    renderLatex(answerResult, data.result_latex || data.result || "—");

    stepsList.innerHTML = "";
    const steps = Array.isArray(data.steps) ? data.steps : [];
    if (steps.length === 0) {
      show(stepsEmpty);
    } else {
      hide(stepsEmpty);
      steps.forEach((s) => {
        const li = document.createElement("li");
        li.className = "step";

        const title = document.createElement("div");
        title.className = "step-title";
        title.textContent = s.title || `Шаг ${s.index}`;

        const formula = document.createElement("div");
        formula.className = "step-formula";
        renderLatex(formula, s.latex || "");

        const expl = document.createElement("div");
        expl.className = "step-explain";
        expl.textContent = s.explanation || "";

        li.appendChild(title);
        li.appendChild(formula);
        li.appendChild(expl);
        stepsList.appendChild(li);
      });
    }

    setupGraph(data.graph_data);

    if (Array.isArray(data.warnings) && data.warnings.length) {
      showError(data.warnings.join(" "));
    } else {
      clearError();
    }
  }

  function setupGraph(graphData) {
    lastGraphData = graphData;
    graphInstance = null;
    graphPlot.innerHTML = "";
    hide(graphReason);
    hide(graphReset);

    if (!graphData || !graphData.can_plot) {
      graphTab.disabled = true;
      graphTab.classList.remove("active");
      const answerTab = document.querySelector('.tab[data-tab="answer"]');
      answerTab && answerTab.click();
      graphReason.textContent =
        (graphData && graphData.reason) || "Для этого выражения график не строится.";
      return;
    }
    graphTab.disabled = false;

    const domain = graphData.domain || { xmin: -10, xmax: 10 };
    currentDomain = { ...domain };

    const fn = graphData.expressions && graphData.expressions[0];

    if (fn && typeof functionPlot === "function" && window.math) {
      try {
        graphInstance = functionPlot({
          target: graphPlot,
          width: graphPlot.clientWidth || 480,
          height: 300,
          grid: true,
          xAxis: { domain: [currentDomain.xmin, currentDomain.xmax] },
          data: [{ fn: fn.js, color: "#2563eb" }],
        });
        attachZoomPan();
        show(graphReset);
        return;
      } catch (_) { /* переходим на точки */ }
    }

    const samples = (graphData.samples || []).filter((p) => Number.isFinite(p.y));
    if (samples.length && typeof functionPlot === "function") {
      try {
        graphInstance = functionPlot({
          target: graphPlot,
          width: graphPlot.clientWidth || 480,
          height: 300,
          grid: true,
          xAxis: { domain: [currentDomain.xmin, currentDomain.xmax] },
          data: [{
            points: samples.map((p) => [p.x, p.y]),
            fnType: "points",
            color: "#2563eb",
          }],
        });
        attachZoomPan();
        show(graphReset);
        return;
      } catch (_) { /* ниже сообщение */ }
    }

    graphReason.textContent = "Не удалось построить график.";
    show(graphReason);
  }

  function attachZoomPan() {
    if (!graphInstance || !graphInstance.root) return;
    const root = graphInstance.root;
    const hasZoom = typeof root.on === "function" || root.__zoom;
    if (!hasZoom) {
      root.addEventListener("wheel", (e) => {
        e.preventDefault();
        const factor = e.deltaY > 0 ? 1.1 : 0.9;
        const mid = (currentDomain.xmin + currentDomain.xmax) / 2;
        const half = ((currentDomain.xmax - currentDomain.xmin) / 2) * factor;
        currentDomain = { xmin: mid - half, xmax: mid + half };
        redrawGraph();
      }, { passive: false });
    }
  }

  function redrawGraph() {
    if (!lastGraphData || !lastGraphData.can_plot) return;
    const fn = lastGraphData.expressions && lastGraphData.expressions[0];
    graphPlot.innerHTML = "";
    if (fn && typeof functionPlot === "function") {
      graphInstance = functionPlot({
        target: graphPlot,
        width: graphPlot.clientWidth || 480,
        height: 300,
        grid: true,
        xAxis: { domain: [currentDomain.xmin, currentDomain.xmax] },
        data: [{ fn: fn.js, color: "#2563eb" }],
      });
    }
  }

  graphReset && graphReset.addEventListener("click", () => {
    if (!lastGraphData) return;
    const domain = lastGraphData.domain || { xmin: -10, xmax: 10 };
    currentDomain = { ...domain };
    redrawGraph();
  });

  window.addEventListener("resize", () => {
    if (lastGraphData && lastGraphData.can_plot) redrawGraph();
  });

  // Необязательно: показать, какая модель настроена на сервере.
  fetch(API_STATUS)
    .then((r) => (r.ok ? r.json() : null))
    .then((info) => {
      if (!info || !info.model) return;
      visionKeyInput.title = `Модель: ${info.model}`;
    })
    .catch(() => { /* статус не критичен */ });

  setMode("solve");
})();