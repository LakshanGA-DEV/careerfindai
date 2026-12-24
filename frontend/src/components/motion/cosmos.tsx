"use client";

import { useEffect, useRef } from "react";
import { useCalm } from "@/lib/calm";

interface Star {
  x: number;
  y: number;
  depth: number;
  size: number;
  phase: number;
  color: string;
}
const COLORS = ["#ffffff", "#ffffff", "#ffffff", "#ffc928", "#c13cff", "#ff5e78"];

/** The sky behind every page: three depths of stars that answer to scrolling and the pointer, and a rare shooting star. */
export function Cosmos() {
  const canvas = useRef<HTMLCanvasElement>(null);
  const calm = useCalm();
  useEffect(() => {
    const element = canvas.current;
    const context = element?.getContext("2d");
    if (!element || !context) return;
    let width = 0;
    let height = 0;
    let frame = 0;
    let last = 0;
    let stars: Star[] = [];
    let comet = { x: 0, y: 0, life: 0, next: performance.now() + 3500 };
    const pointer = { x: 0, y: 0, toX: 0, toY: 0 };

    const draw = (now: number) => {
      context.clearRect(0, 0, width, height);
      pointer.x += (pointer.toX - pointer.x) * 0.06;
      pointer.y += (pointer.toY - pointer.y) * 0.06;
      for (const star of stars) {
        const drift = calm ? 0 : window.scrollY * star.depth * 0.22;
        const x = (((star.x + pointer.x * star.depth * 26) % width) + width) % width;
        const y = (((star.y - drift + pointer.y * star.depth * 26) % height) + height) % height;
        context.globalAlpha = (0.25 + star.depth * 0.6) * (calm ? 0.8 : 0.65 + 0.35 * Math.sin(now / 900 + star.phase));
        context.fillStyle = star.color;
        context.beginPath();
        context.arc(x, y, star.size, 0, 6.283);
        context.fill();
      }
      if (!calm) {
        if (comet.life <= 0 && now > comet.next) comet = { x: width * (0.35 + Math.random() * 0.6), y: height * Math.random() * 0.4, life: 1, next: now + 7000 + Math.random() * 9000 };
        if (comet.life > 0) {
          const length = 130;
          const trail = context.createLinearGradient(comet.x, comet.y, comet.x + length, comet.y - length * 0.45);
          trail.addColorStop(0, "#ffd97a");
          trail.addColorStop(0.3, "#ff5e78aa");
          trail.addColorStop(1, "#c13cff00");
          context.globalAlpha = Math.min(1, comet.life * 1.6);
          context.strokeStyle = trail;
          context.lineWidth = 1.8;
          context.beginPath();
          context.moveTo(comet.x, comet.y);
          context.lineTo(comet.x + length, comet.y - length * 0.45);
          context.stroke();
          comet.x -= 15;
          comet.y += 6.75;
          comet.life -= 0.022;
        }
      }
      context.globalAlpha = 1;
    };
    const loop = (now: number) => {
      frame = requestAnimationFrame(loop);
      if (now - last < 30) return; // about 30 pictures a second are plenty for a background
      last = now;
      draw(now);
    };
    const resize = () => {
      const ratio = Math.min(window.devicePixelRatio || 1, 1.5);
      width = window.innerWidth;
      height = window.innerHeight;
      element.width = width * ratio;
      element.height = height * ratio;
      context.setTransform(ratio, 0, 0, ratio, 0, 0);
      const count = Math.min(190, Math.round((width * height) / 8500));
      stars = Array.from({ length: count }, (_, i) => {
        const depth = [0.15, 0.45, 1][i % 3] ?? 0.45;
        return { x: Math.random() * width, y: Math.random() * height, depth, size: 0.45 + depth * (0.5 + Math.random() * 0.7), phase: Math.random() * 6.3, color: COLORS[Math.floor(Math.random() * COLORS.length)] ?? "#fff" };
      });
      if (calm) draw(0);
    };
    const move = (e: PointerEvent) => {
      pointer.toX = e.clientX / width - 0.5;
      pointer.toY = e.clientY / height - 0.5;
    };
    const visibility = () => {
      cancelAnimationFrame(frame);
      if (!document.hidden && !calm) frame = requestAnimationFrame(loop);
    };
    resize();
    visibility();
    window.addEventListener("resize", resize);
    document.addEventListener("visibilitychange", visibility);
    if (!calm) window.addEventListener("pointermove", move, { passive: true });
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("resize", resize);
      window.removeEventListener("pointermove", move);
      document.removeEventListener("visibilitychange", visibility);
    };
  }, [calm]);
  return (
    <div aria-hidden className="pointer-events-none fixed inset-0 -z-10 overflow-hidden">
      <div className="nebula nebula-a" />
      <div className="nebula nebula-b" />
      <div className="nebula nebula-c" />
      <canvas ref={canvas} className="absolute inset-0 size-full" />
    </div>
  );
}
