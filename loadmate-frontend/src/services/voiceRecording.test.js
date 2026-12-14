import test from "node:test";
import assert from "node:assert/strict";
import { audioFilenameForMime, getMediaRecorderOptions, requestMicrophoneStream } from "./voiceRecording.js";

test("microphone permission failures are surfaced without starting a recording", async () => {
  const mediaDevices = { getUserMedia: async () => { throw Object.assign(new Error("denied"), { name: "NotAllowedError" }); } };
  await assert.rejects(requestMicrophoneStream(mediaDevices, class MediaRecorder {}), /permission was denied/i);
});

test("unsupported browsers are reported clearly", async () => {
  await assert.rejects(requestMicrophoneStream({}, undefined), /not supported by this browser/i);
});

test("recording selects a supported browser MIME type and Agent-compatible file suffix", () => {
  class Recorder {
    static isTypeSupported(type) { return type.startsWith("audio/webm"); }
  }
  assert.deepEqual(getMediaRecorderOptions(Recorder), { mimeType: "audio/webm;codecs=opus" });
  assert.equal(audioFilenameForMime("audio/webm;codecs=opus"), "loadmate-recording.webm");
  assert.equal(audioFilenameForMime("audio/mp4"), "loadmate-recording.mp4");
  assert.throws(() => audioFilenameForMime("video/unknown"), /format the AI Agent cannot accept/i);
});
