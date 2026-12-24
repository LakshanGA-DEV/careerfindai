/** A short burst of light for real achievements: a saved job, a finished step, a passed check. */
export function sparks(from?: Element | null, amount = 26) {
  if (typeof document === "undefined" || document.documentElement.dataset.motion === "calm") return;
  const box = from?.getBoundingClientRect();
  const x = box ? box.left + box.width / 2 : window.innerWidth / 2;
  const y = box ? box.top + box.height / 2 : window.innerHeight * 0.38;
  const canvas = document.createElement("canvas");
  canvas.width = window.innerWidth;
  canvas.height = window.innerHeight;
  canvas.setAttribute("aria-hidden", "true");
  canvas.style.cssText = "position:fixed;inset:0;z-index:80;pointer-events:none";
  const context = canvas.getContext("2d");
  if (!context) return;
  document.body.append(canvas);
  const colors = ["#ffc928", "#ff6a1a", "#ff315a", "#c13cff", "#ff5e78"];
  const bits = Array.from({ length: amount }, (_, i) => {
    const angle = (i / amount) * 6.283 + Math.random() * 0.4;
    const speed = 3 + Math.random() * (amount > 60 ? 11 : 6);
    return { x, y, vx: Math.cos(angle) * speed, vy: Math.sin(angle) * speed - 1.5, size: 1.4 + Math.random() * 2.4, color: colors[i % colors.length] ?? "#ffc928" };
  });
  const start = performance.now();
  const life = amount > 60 ? 1500 : 850;
  const step = (now: number) => {
    const age = (now - start) / life;
    if (age >= 1) return canvas.remove();
    context.clearRect(0, 0, canvas.width, canvas.height);
    context.globalCompositeOperation = "lighter";
    for (const bit of bits) {
      bit.x += bit.vx;
      bit.y += bit.vy;
      bit.vx *= 0.965;
      bit.vy = bit.vy * 0.965 + 0.13;
      context.globalAlpha = 1 - age;
      context.strokeStyle = bit.color;
      context.lineWidth = bit.size;
      context.lineCap = "round";
      context.beginPath();
      context.moveTo(bit.x, bit.y);
      context.lineTo(bit.x - bit.vx * 2.2, bit.y - bit.vy * 2.2);
      context.stroke();
    }
    requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}
