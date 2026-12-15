(() => {
  const { start, falls, normal } = JSON.parse(document.getElementById("daten").textContent);
  const first = Date.parse(start);
  const DAY = 864e5;
  const asText = new Intl.DateTimeFormat("de-DE", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
  const factor = i => falls[i] / normal[i];
  const times = i => factor(i).toLocaleString("de-DE", { maximumFractionDigits: 1, minimumFractionDigits: 1 });
  const when = i => asText.format(first + i * DAY);

  const charts = [...document.querySelectorAll("#tage svg")].map(svg => {
    const { left, right, top, bottom, highest } = Object.fromEntries(
      Object.entries(svg.dataset).map(([k, v]) => [k, Number(v)]));
    const { width, height } = svg.viewBox.baseVal;
    const inner = width - left - right;
    return {
      svg, width,
      x: i => left + i / (falls.length - 1) * inner,
      y: f => top + (highest - f) / (highest - 0.2) * (height - top - bottom),
      index: x => Math.round((x - left) / inner * (falls.length - 1)),
      cursor: svg.querySelector(".cursor"),
    };
  });

  const readout = document.getElementById("anzeige");
  const show = i => {
    readout.textContent = `${when(i)}: ${falls[i]} Einsätze wegen Sturz, ${times(i)}× wie üblich`;
    for (const c of charts) {
      c.cursor.setAttribute("cx", c.x(i));
      c.cursor.setAttribute("cy", c.y(factor(i)));
    }
  };

  for (const c of charts) {
    c.svg.addEventListener("pointermove", event => {
      const box = c.svg.getBoundingClientRect();
      const scale = c.width / box.width;
      const px = (event.clientX - box.left) * scale;
      const py = (event.clientY - box.top) * scale;
      const middle = c.index(px);
      let best = null;
      let distance = Infinity;
      for (let i = Math.max(0, middle - 40); i <= Math.min(falls.length - 1, middle + 40); i++) {
        const d = Math.hypot(c.x(i) - px, c.y(factor(i)) - py);
        if (d < distance) [best, distance] = [i, d];
      }
      if (best !== null) show(best);
    });
  }

  const input = document.getElementById("datum");
  const answer = document.getElementById("antwort");
  const search = () => {
    const i = Math.round((Date.parse(input.value) - first) / DAY);
    if (!(i >= 0 && i < falls.length)) {
      answer.textContent = "Für dieses Datum gibt es keine Daten.";
      return;
    }
    answer.textContent = `Am ${when(i)} gab es ${falls[i]} Einsätze wegen Sturz. ` +
      `Üblich waren in diesen Wochen ${Math.round(normal[i])}.`;
    show(i);
  };
  input.addEventListener("input", search);
  document.getElementById("suche").hidden = false;
  search();
  show(Math.round((Date.parse("2025-12-27") - first) / DAY));
})();
