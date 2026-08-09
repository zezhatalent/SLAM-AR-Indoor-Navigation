import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { api } from './api';
import { speak } from './voice';
import Scene3D from './components/Scene3D.jsx';
import MiniMap from './components/MiniMap.jsx';
import ControlPanel from './components/ControlPanel.jsx';
import VoicePanel from './components/VoicePanel.jsx';
import FieldTestPanel from './components/FieldTestPanel.jsx';
import StatusBar from './components/StatusBar.jsx';
import InfoPanel from './components/InfoPanel.jsx';

export default function App() {
  const [mapData, setMapData] = useState(null);
  const [state, setState] = useState(null);
  const [error, setError] = useState('');
  const [audio, setAudio] = useState(true);
  const [hoverCell, setHoverCell] = useState(null);
  const [fieldResults, setFieldResults] = useState(null);
  const [fieldTraj, setFieldTraj] = useState([]);

  const lastInstrRef = useRef(-1);
  const audioRef = useRef(audio);
  audioRef.current = audio;

  // ------------------------------------------------------------------ #
  const applyState = useCallback((st) => {
    setState(st);
    // Speak new turn-by-turn instructions as they come up.
    const instr = st?.navigation?.instruction;
    if (instr && typeof instr.index === 'number' && instr.index !== lastInstrRef.current) {
      lastInstrRef.current = instr.index;
      if (audioRef.current) speak(instr.text);
    }
  }, []);

  const act = useCallback(async (fn) => {
    try {
      applyState(await fn());
    } catch (e) {
      setError(String(e?.message || e));
    }
  }, [applyState]);

  const onForward = useCallback((d = 1) => act(() => api.move(d)), [act]);
  const onBack = useCallback((d = 1) => act(() => api.move(-d)), [act]);
  const onLeft = useCallback(() => act(() => api.turn(90)), [act]);
  const onRight = useCallback(() => act(() => api.turn(-90)), [act]);
  const onReset = useCallback(() => act(() => api.reset()), [act]);
  const onLoopClosure = useCallback(() => act(() => api.loopClosure()), [act]);
  const onStop = useCallback(() => act(() => api.stopNav()), [act]);

  const onNavigate = useCallback(async (name) => {
    try {
      applyState(await api.navigate(name));
    } catch (e) {
      setError(String(e?.message || e));
    }
  }, [applyState]);

  const onNavigatePoint = useCallback(async (x, y) => {
    try {
      applyState(await api.navigatePoint(x, y));
    } catch (e) {
      setError(String(e?.message || e));
    }
  }, [applyState]);

  const onVoice = useCallback(async (text) => {
    try {
      const r = await api.voice(text);
      if (audioRef.current) speak(r.message);
      if (r.state) applyState(r.state);
      return r;
    } catch (e) {
      setError(String(e?.message || e));
    }
  }, [applyState]);

  const onFieldTest = useCallback(async (destination, trials) => {
    try {
      const r = await api.fieldtest({
        destination,
        trials,
        noise_levels: [0.1, 0.25, 0.5],
        run_baseline: true,
        baseline_trials: 80,
      });
      setFieldResults(r);
      const traj = [];
      for (const [k, v] of Object.entries(r.noise_levels || {})) {
        if (v.sample && v.sample.trajectory) {
          traj.push({ noise: Number(k), trajectory: v.sample.trajectory });
        }
      }
      setFieldTraj(traj);
      return r;
    } catch (e) {
      setError(String(e?.message || e));
    }
  }, []);

  // ------------------------------------------------------------------ #
  // Keyboard navigation
  useEffect(() => {
    const onKey = (e) => {
      if (e.key === 'ArrowUp') onForward(1);
      else if (e.key === 'ArrowDown') onBack(1);
      else if (e.key === 'ArrowLeft') onLeft();
      else if (e.key === 'ArrowRight') onRight();
      else if (e.key === ' ') {
        e.preventDefault();
        onStop();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onForward, onBack, onLeft, onRight, onStop]);

  // ------------------------------------------------------------------ #
  // Boot: load the map, then poll the state
  useEffect(() => {
    let stop = false;
    (async () => {
      try {
        const m = await api.map();
        if (!stop) setMapData(m);
      } catch (e) {
        setError('Backend not reachable. Start the FastAPI server with start.bat - ' + (e?.message || e));
      }
    })();

    const poll = async () => {
      try {
        const st = await api.state();
        applyState(st);
      } catch (_) {
        /* backend temporarily down - ignore during polling */
      }
    };
    poll();
    const iv = setInterval(poll, 700);
    return () => {
      stop = true;
      clearInterval(iv);
    };
  }, [applyState]);

  // ------------------------------------------------------------------ #
  const room = useMemo(() => {
    const loc = state?.localization;
    if (!loc || !mapData) return '—';
    for (const r of mapData.rooms) {
      if (loc.x >= r.x0 && loc.x <= r.x1 && loc.y >= r.y0 && loc.y <= r.y1) return r.name;
    }
    return 'Corridor';
  }, [state, mapData]);

  // ------------------------------------------------------------------ #
  return (
    <div className="app">
      <header className="app-header">
        <div>
          <h1>
            SLAM-AR Indoor Navigation Assistant <span className="tag">Simulation</span>
          </h1>
          <p className="sub">
            ARCore-style SLAM indoor navigation for the visually impaired · synthetic college
            floor plan · Project 15
          </p>
        </div>
      </header>

      {error && (
        <div className="error-banner" onClick={() => setError('')}>
          {error}
        </div>
      )}

      <div className="app-body">
        <main className="viewport">
          {mapData ? (
            <Scene3D
              mapData={mapData}
              state={state}
              fieldTraj={fieldTraj}
              onSelect={onNavigatePoint}
              onHover={setHoverCell}
            />
          ) : (
            <div className="loading">Loading 3D scene…</div>
          )}
          {mapData && <MiniMap mapData={mapData} state={state} fieldTraj={fieldTraj} />}
          {hoverCell && (
            <div className="hover-readout">
              Hover: ({hoverCell[0]}, {hoverCell[1]}) · {hoverCell[2]}
            </div>
          )}
        </main>

        <aside className="sidebar">
          <StatusBar state={state} room={room} />
          <InfoPanel />
          <ControlPanel
            state={state}
            mapData={mapData}
            onForward={onForward}
            onBack={onBack}
            onLeft={onLeft}
            onRight={onRight}
            onReset={onReset}
            onLoopClosure={onLoopClosure}
            onNavigate={onNavigate}
            onStop={onStop}
            audio={audio}
            setAudio={setAudio}
            onSpeak={speak}
          />
          <VoicePanel onVoice={onVoice} audio={audio} setAudio={setAudio} />
          <FieldTestPanel mapData={mapData} onRun={onFieldTest} results={fieldResults} />
        </aside>
      </div>
    </div>
  );
}
