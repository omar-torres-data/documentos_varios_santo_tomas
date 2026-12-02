// Ventana flotante del docente: arrastrar, minimizar, ampliar, cerrar y abrir.
// Todo ocurre en el navegador (sin recargar Streamlit), por eso nunca interrumpe al docente.
// El estado se guarda en sessionStorage: sobrevive a las recargas de Streamlit.
(() => {
  if (window.__tpDocente) { window.__tpDocente.aplicar(); return; }

  const CLAVE = "tutorpro.docente";
  const POR_DEFECTO = { visible: false, min: false, grande: false, x: null, y: null, visto: 0,
                        abiertaPorRespuesta: false };
  let estado;
  try { estado = { ...POR_DEFECTO, ...JSON.parse(sessionStorage.getItem(CLAVE) || "{}") }; }
  catch (e) { estado = { ...POR_DEFECTO }; }
  const guardar = () => { try { sessionStorage.setItem(CLAVE, JSON.stringify(estado)); } catch (e) {} };

  const panel = () => document.querySelector(".st-key-docente");
  const cabecera = () => document.querySelector(".tp-cabecera");
  const mensajes = () => document.querySelector(".st-key-docente_mensajes");
  const boton = () => document.querySelector("#tp-btn-docente");

  // ---------------------------------------------------------------- posición
  function limitar(x, y, p) {
    const maxX = window.innerWidth - p.offsetWidth - 8;
    const maxY = window.innerHeight - p.offsetHeight - 8;
    return [Math.min(Math.max(8, x), Math.max(8, maxX)), Math.min(Math.max(8, y), Math.max(8, maxY))];
  }

  function posicionar(p) {
    if (estado.x === null) {                    // posición por defecto (definida en el CSS)
      p.style.left = p.style.top = p.style.right = p.style.bottom = "";
      return;
    }
    const [x, y] = limitar(estado.x, estado.y, p);
    Object.assign(p.style, { left: `${x}px`, top: `${y}px`, right: "auto", bottom: "auto" });
  }

  // ---------------------------------------------------------------- arrastre
  let arrastre = null;
  function iniciarArrastre(ev) {
    if (ev.button !== 0 || ev.target.closest("[data-tp]")) return;
    const p = panel();
    if (!p) return;
    const r = p.getBoundingClientRect();
    arrastre = { dx: ev.clientX - r.left, dy: ev.clientY - r.top };
    p.classList.add("tp-arrastrando");
    ev.preventDefault();
  }
  document.addEventListener("pointermove", (ev) => {
    const p = panel();
    if (!arrastre || !p) return;
    [estado.x, estado.y] = limitar(ev.clientX - arrastre.dx, ev.clientY - arrastre.dy, p);
    posicionar(p);
  });
  document.addEventListener("pointerup", () => {
    if (!arrastre) return;
    arrastre = null;
    panel()?.classList.remove("tp-arrastrando");
    guardar();
  });
  window.addEventListener("resize", () => aplicar());

  // ---------------------------------------------------------------- controles
  function alternar(campo) {
    estado[campo] = !estado[campo];
    if (campo === "visible" && estado.visible) estado.min = false;
    aplicar();
  }

  function enlazar(c, b) {
    if (c && !c.dataset.tpEnlazado) {
      c.dataset.tpEnlazado = "1";
      c.addEventListener("click", (ev) => {
        const accion = ev.target.closest("[data-tp]")?.dataset.tp;
        if (accion === "cerrar") { estado.visible = false; aplicar(); }
        else if (accion === "min") alternar("min");
        else if (accion === "tamano") alternar("grande");
      });
      c.addEventListener("pointerdown", iniciarArrastre);
      c.addEventListener("dblclick", (ev) => {      // doble clic: vuelve a su lugar
        if (ev.target.closest("[data-tp]")) return;
        estado.x = estado.y = null;
        aplicar();
      });
    }
    if (b && !b.dataset.tpEnlazado) {
      b.dataset.tpEnlazado = "1";
      b.addEventListener("click", () => alternar("visible"));
    }
  }

  // ---------------------------------------------------------------- estado → pantalla
  let ultimoTotal = -1;
  function aplicar() {
    const p = panel(), c = cabecera(), b = boton();
    if (!p) return;
    const total = Number(c?.dataset.total || 0);
    const escribiendo = c?.dataset.pendiente === "1";

    // El docente empieza a responder: la ventana se abre UNA vez por respuesta.
    // Si el estudiante la cierra mientras escribe, se respeta (la respuesta sigue llegando).
    if (escribiendo && !estado.abiertaPorRespuesta) {
      estado.visible = true;
      estado.min = false;
      estado.abiertaPorRespuesta = true;
    }
    if (!escribiendo) estado.abiertaPorRespuesta = false;
    if (total < estado.visto) estado.visto = total;          // nueva sesión
    if (estado.visible && !estado.min) estado.visto = Math.max(estado.visto, total);

    p.classList.toggle("tp-oculto", !estado.visible);
    p.classList.toggle("tp-min", estado.min);
    p.classList.toggle("tp-grande", estado.grande);
    posicionar(p);
    enlazar(c, b);

    if (b) {
      const nuevos = Math.max(0, total - estado.visto);
      b.classList.toggle("tp-abierto", estado.visible);
      b.classList.toggle("tp-nuevo", !estado.visible && nuevos > 0);
      b.classList.toggle("tp-cerrado", !estado.visible && nuevos === 0);
      const badge = b.querySelector(".tp-badge");
      const texto = !estado.visible && nuevos ? `· ${nuevos} nuevo(s)` : "";
      if (badge && badge.textContent !== texto) badge.textContent = texto;
    }

    const m = mensajes();
    if (m && (escribiendo || total !== ultimoTotal)) m.scrollTop = m.scrollHeight;
    ultimoTotal = total;
    guardar();
  }

  // Streamlit redibuja la página: se vuelve a aplicar el estado (como máximo una vez por cuadro)
  let programado = false;
  new MutationObserver(() => {
    if (programado) return;
    programado = true;
    requestAnimationFrame(() => { programado = false; aplicar(); });
  }).observe(document.body, { childList: true, subtree: true });

  window.__tpDocente = { aplicar };
  aplicar();
})();
