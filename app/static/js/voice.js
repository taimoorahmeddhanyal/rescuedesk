
const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
let recognition = null;
let isRecording = false;
let voiceMuted = false;

function setVoiceStatus(msg) {
  const el = document.getElementById("voiceStatus");
  if (el) el.textContent = msg;
}

function speakText(text) {
  if (voiceMuted || !("speechSynthesis" in window)) return;
  window.speechSynthesis.cancel();
  const utter = new SpeechSynthesisUtterance(text);
  utter.lang = "en-US";
  utter.rate = 1.0;
  window.speechSynthesis.speak(utter);
}

function applyExtractedFields(data) {
  const setVal = (id, v) => { const el = document.getElementById(id); if (el && v !== undefined) el.value = v; };
  setVal("source", data.source || "Voice Call");
  setVal("zone", data.zone);
  setVal("water", data.water_level_m);
  setVal("rain", data.rainfall_mm_h);
  setVal("temp", data.temp_c);
  setVal("smoke", data.smoke_aqi);
  setVal("structRisk", data.structural_risk);
  setVal("trapped", data.trapped_count);
  setVal("note", data.note);
}

async function sendTranscriptToVoiceAgent(transcript) {
  setVoiceStatus("Voice Agent parsing transcript...");
  const res = await fetch("/api/v1/voice/parse", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ transcript }),
  });
  const data = await res.json();
  applyExtractedFields(data);
  setVoiceStatus(`Parsed: ${data.zone} · ${data.trapped_count} trapped`);
}

function initVoiceAgent() {
  const btn = document.getElementById("voiceBtn");
  const parseBtn = document.getElementById("parseTranscriptBtn");
  const muteBtn = document.getElementById("muteBtn");

  if (muteBtn) {
    muteBtn.addEventListener("click", () => {
      voiceMuted = !voiceMuted;
      muteBtn.textContent = voiceMuted ? "Voice: OFF" : "Voice: ON";
      if (voiceMuted && "speechSynthesis" in window) window.speechSynthesis.cancel();
    });
  }

  if (parseBtn) {
    parseBtn.addEventListener("click", async () => {
      const text = document.getElementById("note").value.trim();
      if (!text) return setVoiceStatus("Type or record a call transcript first.");
      await sendTranscriptToVoiceAgent(text);
    });
  }

  if (!btn) return;
  if (!SpeechRecognition) {
    btn.disabled = true;
    setVoiceStatus("Browser mic unavailable — paste transcript & click Parse Note.");
    return;
  }

  recognition = new SpeechRecognition();
  recognition.lang = "en-US";
  recognition.interimResults = false;

  btn.addEventListener("click", () => {
    if (!isRecording) {
      isRecording = true;
      btn.textContent = "Stop Recording";
      setVoiceStatus("Listening to emergency call...");
      recognition.start();
    } else {
      recognition.stop();
    }
  });

  recognition.onresult = async (event) => {
    const transcript = event.results[0][0].transcript;
    document.getElementById("note").value = transcript;
    await sendTranscriptToVoiceAgent(transcript);
  };
  recognition.onerror = () => setVoiceStatus("Mic error — try again or paste transcript.");
  recognition.onend = () => {
    isRecording = false;
    btn.textContent = "Start Voice Call";
  };
}

window.RescueDeskVoice = { initVoiceAgent, speakText };
