import { useEffect, useRef } from 'react';

function hexToRgba(hex, a) {
  const n = hex.replace('#', '');
  const r = parseInt(n.substring(0, 2), 16);
  const g = parseInt(n.substring(2, 4), 16);
  const b = parseInt(n.substring(4, 6), 16);
  return `rgba(${r},${g},${b},${a})`;
}

export default function MiniMap({ mapData, state, fieldTraj }) {
  const ref = useRef();

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas || !mapData) return;
    const ctx = canvas.getContext('2d');
    const W = mapData.width;
    const H = mapData.height;
    const S = canvas.width / W;
    // Grid y (north = up) maps to canvas y (down), so flip the axis.
    const CY = (gy) => (H - gy) * S;
    const doorSet = new Set(mapData.doors.map((d) => d[0] + ',' + d[1]));

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // cells
    const wallC = '#3d4c5a';
    const roomC = '#cfe0e9';
    const corrC = '#a3b7c3';
    const doorC = '#f2c94c';
    for (let y = 0; y < H; y++) {
      for (let x = 0; x < W; x++) {
        let c = mapData.grid[y][x] === 1 ? wallC : mapData.corridor[y][x] ? corrC : roomC;
        if (mapData.grid[y][x] !== 1 && doorSet.has(x + ',' + y)) c = doorC;
        ctx.fillStyle = c;
        ctx.fillRect(x * S, CY(y + 1), S, S);
      }
    }

    // room labels
    ctx.font = `bold ${Math.max(6, 6.5 * (S / 10))}px sans-serif`;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillStyle = '#2c3e50';
    mapData.rooms.forEach((r) => {
      const cx = ((r.x0 + r.x1 + 1) / 2) * S;
      const cy = CY((r.y0 + r.y1 + 1) / 2);
      ctx.fillText(r.name, cx, cy);
    });

    // hazard zones
    mapData.hazards.forEach((h) => {
      ctx.beginPath();
      ctx.arc((h.x + 0.5) * S, CY(h.y + 0.5), h.radius * S, 0, Math.PI * 2);
      ctx.fillStyle = hexToRgba(h.colour, 0.32);
      ctx.fill();
      ctx.strokeStyle = h.colour;
      ctx.lineWidth = 1.5;
      ctx.stroke();
    });

    // field-test trajectories
    fieldTraj.forEach((t, ti) => {
      ctx.beginPath();
      t.trajectory.forEach((p, j) => {
        const px = (p[0] + 0.5) * S;
        const py = CY(p[1] + 0.5);
        if (j === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      });
      ctx.strokeStyle = ['#fb8c00', '#ffb74d', '#ffe082'][ti % 3];
      ctx.lineWidth = 1.2;
      ctx.stroke();
    });

    // planned path
    const path = state?.navigation?.path;
    if (path && path.length) {
      ctx.beginPath();
      path.forEach((p, j) => {
        const px = (p[0] + 0.5) * S;
        const py = CY(p[1] + 0.5);
        if (j === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      });
      ctx.strokeStyle = '#2196f3';
      ctx.lineWidth = 3;
      ctx.lineJoin = 'round';
      ctx.stroke();
    }

    // goal
    const goal = state?.navigation?.goal;
    if (goal) {
      ctx.beginPath();
      ctx.arc((goal[0] + 0.5) * S, CY(goal[1] + 0.5), 5, 0, Math.PI * 2);
      ctx.fillStyle = '#ef5350';
      ctx.fill();
    }

    // user
    const loc = state?.localization;
    if (loc) {
      const cx = loc.x * S;
      const cy = CY(loc.y);
      ctx.save();
      ctx.translate(cx, cy);
      ctx.rotate((-loc.heading * Math.PI) / 180);
      ctx.beginPath();
      ctx.moveTo(9, 0);
      ctx.lineTo(-6, 6);
      ctx.lineTo(-6, -6);
      ctx.closePath();
      ctx.fillStyle = '#2e7d32';
      ctx.fill();
      ctx.strokeStyle = '#1b5e20';
      ctx.lineWidth = 1;
      ctx.stroke();
      ctx.restore();
      ctx.font = 'bold 10px sans-serif';
      ctx.fillStyle = '#1b5e20';
      ctx.fillText('YOU', cx, cy - 14);
    }
  }, [mapData, state, fieldTraj]);

  return (
    <div className="minimap-wrap">
      <canvas ref={ref} width={480} height={400} className="minimap" />
      <div className="minimap-title">2D Grid Map · click 3D scene to set destination</div>
    </div>
  );
}
