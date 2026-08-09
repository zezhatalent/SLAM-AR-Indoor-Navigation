import { useRef, useState } from 'react';
import { getSR } from '../voice';

export default function VoicePanel({ onVoice, audio, setAudio }) {
  const [listening, setListening] = useState(false);
  const [transcript, setTranscript] = useState('');
  const [cmd, setCmd] = useState('');
  const recRef = useRef(null);
  const SR = getSR();
  const supported = !!SR;

  const startListen = () => {
    if (!SR) return;
    const rec = new SR();
    rec.lang = 'en-US';
    rec.interimResults = false;
    rec.maxAlternatives = 1;
    rec.onresult = (e) => {
      const t = e.results[0][0].transcript;
      setTranscript(t);
      setListening(false);
      onVoice(t);
    };
    rec.onerror = () => setListening(false);
    rec.onend = () => setListening(false);
    recRef.current = rec;
    rec.start();
    setListening(true);
  };

  const stopListen = () => {
    recRef.current?.stop();
    setListening(false);
  };

  const sendText = () => {
    if (!cmd.trim()) return;
    setTranscript(cmd.trim());
    onVoice(cmd.trim());
    setCmd('');
  };

  return (
    <section className="panel">
      <h2>Voice Interface</h2>
      <p className="muted">Module 5 · Web Speech API (speech-to-text + TTS)</p>

      <div className="row">
        <button
          className={listening ? 'listening' : 'primary'}
          onClick={listening ? stopListen : startListen}
          disabled={!supported}
        >
          {listening ? '⏹ Stop Listening' : '🎤 Listen'}
        </button>
        <label>
          <input type="checkbox" checked={audio} onChange={(e) => setAudio(e.target.checked)} />
          TTS on
        </label>
      </div>

      {!supported && (
        <p className="warning">
          Speech recognition is not supported in this browser (try Chrome or Edge).
          Use the text box below instead.
        </p>
      )}

      {transcript && <div className="transcript">You said: “{transcript}”</div>}

      <div className="row">
        <input
          value={cmd}
          onChange={(e) => setCmd(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter') sendText();
          }}
          placeholder='e.g. "go to library"'
        />
        <button onClick={sendText}>Send</button>
      </div>

      <div className="voice-help">
        Try: “go to restroom”, “turn left”, “walk forward 3”, “where am I”, “any hazards”,
        “stop”.
      </div>
    </section>
  );
}
