const ROWS = [
  ['M1 · Indoor Map',       'Grid-based college floor plan with 18 rooms, H-shaped corridors, and 7 hazard zones'],
  ['M2 · Localization',     'Simulated SLAM: tracks position + heading with Gaussian noise and drift'],
  ['M3 · Hazard Detection', 'Pre-defined zones produce CAUTION / WARNING / INSIDE alerts (YOLOv8 sim)'],
  ['M4 · Path Planning',    'Weighted A* with hazard-aware cost on the grid graph'],
  ['M5 · Voice Interface',  'Web Speech API: voice command input + spoken turn-by-turn guidance (TTS)'],
  ['M6 · Field Testing',    'Automated trials measuring success rate, path deviation and accuracy vs noise'],
];

export default function InfoPanel() {
  return (
    <section className="panel info-panel">
      <h2>Modules Overview</h2>
      <ul>
        {ROWS.map(([t, d]) => (
          <li key={t}>
            <b>{t}</b> — {d}
          </li>
        ))}
      </ul>
    </section>
  );
}
