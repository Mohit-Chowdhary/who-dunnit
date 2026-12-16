import { useEffect, useRef } from "react";
import { pixels, SIZE } from "./_pictures";

/** A player's picture. Always shown beside their name, so screen readers skip it. */
export function Picture({ picture }: { picture: string }) {
  const canvas = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const pen = canvas.current?.getContext("2d");
    if (!pen) return;
    pixels(picture).forEach((colour, i) => {
      pen.fillStyle = colour;
      pen.fillRect(i % SIZE, Math.floor(i / SIZE), 1, 1);
    });
  }, [picture]);

  return <canvas ref={canvas} className="picture" width={SIZE} height={SIZE} aria-hidden="true" />;
}
