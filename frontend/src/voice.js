// Web Speech API helpers (TTS + speech recognition).

export function speak(text) {
  if (!text || typeof window === 'undefined') return;
  if (!('speechSynthesis' in window)) return;
  window.speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.rate = 1.05;
  u.pitch = 1.0;
  u.lang = 'en-US';
  window.speechSynthesis.speak(u);
}

export function getSR() {
  if (typeof window === 'undefined') return null;
  return window.SpeechRecognition || window.webkitSpeechRecognition || null;
}

export function speechSupported() {
  return (typeof window !== 'undefined' && 'speechSynthesis' in window) || !!getSR();
}
