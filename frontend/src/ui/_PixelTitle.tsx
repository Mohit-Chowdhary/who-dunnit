import { useEffect, useRef } from "react";

const FONT = '700 62px "Tinos"';
const HEIGHT = 50; // In the title's own big pixels
const NARROWER = 0.5;
const GAP = 1.5;
const ENLARGED = 4; // How many screen pixels each big pixel covers, if there's room
const SOLID = 105; // Pixels at least this opaque, out of 255, become black

/** A page title in tall pixel lettering. Drawn small, then enlarged without smoothing. */
export function PixelTitle({ text }: { text: string }) {
  const canvas = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    let cancelled = false;
    void document.fonts.load(FONT, text).then(() => {
      if (!cancelled && canvas.current) draw(canvas.current, text);
    });
    return () => {
      cancelled = true;
    };
  }, [text]);

  return (
    <h1 className="pixel-title">
      <span className="for-screen-readers">{text}</span>
      <canvas ref={canvas} aria-hidden="true" width={1} height={HEIGHT} />
    </h1>
  );
}

function draw(canvas: HTMLCanvasElement, text: string) {
  const pen = canvas.getContext("2d");
  if (!pen) return;
  const letters = [...text.toUpperCase()];
  pen.font = FONT;
  const widths = letters.map((letter) => pen.measureText(letter).width * NARROWER + GAP);

  canvas.width = Math.ceil(widths.reduce((total, width) => total + width, 4)); // Also clears it
  canvas.style.width = `${canvas.width * ENLARGED}px`;
  pen.font = FONT;
  pen.fillStyle = getComputedStyle(canvas).color;
  pen.scale(NARROWER, 1);
  let x = 2;
  letters.forEach((letter, i) => {
    pen.fillText(letter, Math.round(x) / NARROWER, HEIGHT - 4);
    x += widths[i] ?? 0;
  });

  const image = pen.getImageData(0, 0, canvas.width, canvas.height);
  for (let i = 3; i < image.data.length; i += 4) {
    image.data[i] = (image.data[i] ?? 0) >= SOLID ? 255 : 0;
  }
  pen.putImageData(image, 0, 0);
}
