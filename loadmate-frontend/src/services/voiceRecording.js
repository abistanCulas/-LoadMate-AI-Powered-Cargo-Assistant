export async function requestMicrophoneStream(mediaDevices, MediaRecorderClass) {
  if (!mediaDevices?.getUserMedia || !MediaRecorderClass) {
    throw new Error("Audio recording is not supported by this browser.");
  }
  try {
    return await mediaDevices.getUserMedia({ audio: true });
  } catch (error) {
    if (["NotAllowedError", "PermissionDeniedError", "SecurityError"].includes(error?.name)) {
      throw new Error("Microphone permission was denied. Allow microphone access and try again.", { cause: error });
    }
    throw new Error("Could not access the microphone. Check your device and try again.", { cause: error });
  }
}

export function getMediaRecorderOptions(MediaRecorderClass) {
  const supportedTypes = ["audio/webm;codecs=opus", "audio/ogg;codecs=opus", "audio/mp4"];
  const mimeType = supportedTypes.find((type) => MediaRecorderClass.isTypeSupported?.(type));
  return mimeType ? { mimeType } : undefined;
}

export function audioFilenameForMime(mimeType = "") {
  const normalized = mimeType.split(";")[0].trim().toLowerCase();
  const extensions = {
    "audio/webm": "webm",
    "audio/ogg": "ogg",
    "audio/mp4": "mp4",
    "audio/aac": "aac",
    "audio/flac": "flac",
    "audio/mpeg": "mp3",
    "audio/wav": "wav",
    "audio/x-wav": "wav",
  };
  const extension = extensions[normalized];
  if (!extension) throw new Error("This browser produced an audio format the AI Agent cannot accept.");
  return `loadmate-recording.${extension}`;
}
