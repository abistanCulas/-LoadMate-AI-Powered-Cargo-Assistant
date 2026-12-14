import { useEffect, useRef, useState } from "react";
import { ArrowLeft, CheckCircle2, Mic, Send, Sparkles, Square } from "lucide-react";
import { Link } from "react-router-dom";
import DashboardHeader from "../../components/DashboardHeader";
import LocationPickerMap from "../../components/LocationPickerMap";
import { getSavedLanguage, translations } from "../../services/translations";
import { api, mergeOrderDraft, mergeVoiceCargoRequest } from "../../services/api";
import { audioFilenameForMime, getMediaRecorderOptions, requestMicrophoneStream } from "../../services/voiceRecording";
import {
  applyMapLocationSelection,
  locationConfirmationStillMatches,
  removeMapLocation,
  unconfirmedLocations,
  validateCoordinates,
} from "../../services/orderLocations";

const languageOptions = [
  { code: "en", label: "English" },
  { code: "ta", label: "தமிழ்" },
  { code: "si", label: "සිංහල" },
];

const voiceStatusText = {
  en: { requesting: "Requesting microphone access…", recording: "Recording… Select stop when finished.", uploading: "Uploading audio…", processing: "Audio uploaded. Transcribing and extracting cargo details…", success: "Voice request processed." },
  ta: { requesting: "மைக்ரோஃபோன் அனுமதி கோரப்படுகிறது…", recording: "பதிவு செய்கிறது… முடிந்ததும் நிறுத்தவும்.", uploading: "ஒலி பதிவேற்றப்படுகிறது…", processing: "ஒலி பதிவேற்றப்பட்டது. உரையாக்கம் மற்றும் சரக்கு விவரங்கள் தயாராகின்றன…", success: "குரல் கோரிக்கை செயலாக்கப்பட்டது." },
  si: { requesting: "මයික්‍රෆෝනයට අවසර ඉල්ලමින්…", recording: "පටිගත කරමින්… අවසන් වූ විට නවත්වන්න.", uploading: "ශ්‍රව්‍ය උඩුගත කරමින්…", processing: "ශ්‍රව්‍ය උඩුගත විය. පිටපත් කිරීම සහ භාණ්ඩ විස්තර සකසමින්…", success: "හඬ ඉල්ලීම සකස් කළා." },
};

export default function CreateOrder() {
  const [uiLang, setUiLang] = useState(getSavedLanguage);
  const [language, setLanguage] = useState(({ English: "en", Sinhala: "si", Tamil: "ta" })[getSavedLanguage()] || "en");
  const [message, setMessage] = useState("");
  const [messages, setMessages] = useState([]);
  const [orderDraft, setOrderDraft] = useState(null);
  const [missingFields, setMissingFields] = useState([]);
  const [validationErrors, setValidationErrors] = useState([]);
  const [isReady, setIsReady] = useState(false);
  const [hasTextReadiness, setHasTextReadiness] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [aiError, setAiError] = useState("");
  const [voiceStatus, setVoiceStatus] = useState("idle");
  const [voiceError, setVoiceError] = useState("");
  const [recordedAudio, setRecordedAudio] = useState(null);
  const [mapTarget, setMapTarget] = useState("pickup");
  const [pendingLocations, setPendingLocations] = useState({ pickup: null, dropoff: null });
  const [locationConfirmations, setLocationConfirmations] = useState({ pickup: false, dropoff: false });
  const [locationError, setLocationError] = useState("");
  const recorderRef = useRef(null);
  const streamRef = useRef(null);
  const t = translations[uiLang] || translations.English;
  const isVoiceBusy = ["requesting", "recording", "uploading", "processing"].includes(voiceStatus);
  const isBusy = isLoading || isVoiceBusy;

  useEffect(() => {
    const handleLang = (event) => {
      const nextLanguage = event?.detail?.language || getSavedLanguage();
      setUiLang(nextLanguage);
      setLanguage(({ English: "en", Sinhala: "si", Tamil: "ta" })[nextLanguage] || "en");
    };
    window.addEventListener("loadmate-language-change", handleLang);
    return () => window.removeEventListener("loadmate-language-change", handleLang);
  }, []);

  const applyReadiness = (fields, ready, errors = []) => {
    setMissingFields(fields || []);
    setValidationErrors(errors || []);
    setIsReady(Boolean(ready));
  };

  const updateDraftFromAssistant = (updatedDraft) => {
    const nextDraft = mergeOrderDraft(orderDraft, updatedDraft);
    setOrderDraft(nextDraft);
    setLocationConfirmations((previous) => ({
      pickup: previous.pickup && locationConfirmationStillMatches(orderDraft, nextDraft, "pickup"),
      dropoff: previous.dropoff && locationConfirmationStillMatches(orderDraft, nextDraft, "dropoff"),
    }));
  };

  const onMapSelect = ({ latitude, longitude }) => {
    try {
      const coordinates = validateCoordinates(latitude, longitude);
      setPendingLocations((previous) => ({ ...previous, [mapTarget]: { ...coordinates, label: "" } }));
      setLocationConfirmations((previous) => ({ ...previous, [mapTarget]: false }));
      setLocationError("");
    } catch (error) {
      setLocationError(error.message);
    }
  };

  const confirmMapLocation = () => {
    try {
      const nextDraft = applyMapLocationSelection(orderDraft, mapTarget, pendingLocations[mapTarget]);
      setOrderDraft(nextDraft);
      setLocationConfirmations((previous) => ({ ...previous, [mapTarget]: true }));
      setPendingLocations((previous) => ({ ...previous, [mapTarget]: null }));
      setLocationError("");
    } catch (error) {
      setLocationError(error.message);
    }
  };

  const removeLocation = (type) => {
    setOrderDraft((previous) => removeMapLocation(previous, type));
    setPendingLocations((previous) => ({ ...previous, [type]: null }));
    setLocationConfirmations((previous) => ({ ...previous, [type]: false }));
    setLocationError("");
  };

  const handleConversationSubmit = async (event) => {
    event.preventDefault();
    const userMessage = message.trim();
    if (!userMessage || isBusy) return;

    setMessage("");
    setAiError("");
    setMessages((previous) => [...previous, { role: "user", text: userMessage }]);
    setIsLoading(true);
    try {
      const result = await api.completeOrderConversation(userMessage, language, orderDraft);
      updateDraftFromAssistant(result.updated_order_draft);
      applyReadiness(result.missing_fields, result.is_ready, result.validation_errors);
      setHasTextReadiness(true);
      if (result.next_question) setMessages((previous) => [...previous, { role: "assistant", text: result.next_question }]);
      if (result.validation_errors?.length) setAiError(result.validation_errors.join(" "));
    } catch (error) {
      setAiError(error.message || "Could not reach the AI Agent. Check the connection and try again.");
    } finally {
      setIsLoading(false);
    }
  };

  const uploadRecordedAudio = async (recording) => {
    setRecordedAudio(recording);
    setVoiceError("");
    setVoiceStatus("uploading");
    try {
      const result = await api.uploadVoiceRequest(
        recording.blob,
        recording.filename,
        language,
        orderDraft,
        () => setVoiceStatus("processing"),
      );
      if (result.transcription) {
        setMessages((previous) => [...previous, { role: "transcript", text: result.transcription }]);
      }
      updateDraftFromAssistant(mergeVoiceCargoRequest(orderDraft, result.cargo_request));
      applyReadiness(result.missing_fields, false);
      setHasTextReadiness(false);
      if (result.clarification_message) {
        setMessages((previous) => [...previous, { role: "assistant", text: result.clarification_message }]);
      }
      if (result.detected_language && ["en", "si", "ta"].includes(result.detected_language)) {
        setLanguage(result.detected_language);
      }
      setVoiceStatus("success");
      setRecordedAudio(null);
    } catch (error) {
      setVoiceError(error.message || "Audio upload failed. Retry the recording.");
      setVoiceStatus("error");
    }
  };

  const stopRecording = () => {
    const recorder = recorderRef.current;
    if (recorder && recorder.state === "recording") recorder.stop();
  };

  const startRecording = async () => {
    if (isBusy) return;
    setVoiceError("");
    setRecordedAudio(null);
    setVoiceStatus("requesting");
    try {
      const Recorder = window.MediaRecorder;
      const stream = await requestMicrophoneStream(navigator.mediaDevices, Recorder);
      streamRef.current = stream;
      const options = getMediaRecorderOptions(Recorder);
      const recorder = options ? new Recorder(stream, options) : new Recorder(stream);
      const chunks = [];
      recorderRef.current = recorder;
      recorder.ondataavailable = (event) => {
        if (event.data?.size) chunks.push(event.data);
      };
      recorder.onerror = () => {
        recorder.onstop = null;
        stream.getTracks().forEach((track) => track.stop());
        streamRef.current = null;
        recorderRef.current = null;
        setVoiceError("The browser could not record audio. Please try again.");
        setVoiceStatus("error");
      };
      recorder.onstop = () => {
        stream.getTracks().forEach((track) => track.stop());
        streamRef.current = null;
        recorderRef.current = null;
        if (!chunks.length) {
          setVoiceError("No audio was recorded. Try recording again.");
          setVoiceStatus("error");
          return;
        }
        try {
          const mimeType = recorder.mimeType || chunks[0].type;
          const blob = new Blob(chunks, { type: mimeType });
          if (!blob.size) throw new Error("No audio was recorded. Try recording again.");
          void uploadRecordedAudio({ blob, filename: audioFilenameForMime(mimeType) });
        } catch (error) {
          setVoiceError(error.message);
          setVoiceStatus("error");
        }
      };
      recorder.start();
      setVoiceStatus("recording");
    } catch (error) {
      setVoiceError(error.message || "Could not start microphone recording.");
      setVoiceStatus("error");
    }
  };

  useEffect(() => () => {
    if (recorderRef.current) {
      recorderRef.current.onstop = null;
      if (recorderRef.current.state === "recording") recorderRef.current.stop();
    }
    streamRef.current?.getTracks().forEach((track) => track.stop());
  }, []);

  const draftFields = orderDraft ? [
    ["Cargo", orderDraft.cargo_type],
    ["Quantity", orderDraft.quantity == null ? null : `${orderDraft.quantity}${orderDraft.unit ? ` ${orderDraft.unit}` : ""}`],
    ["Weight", orderDraft.weight_kg == null ? null : `${orderDraft.weight_kg} kg`],
    ["Deadline", orderDraft.deadline],
  ].filter(([, value]) => value) : [];
  const mapPoint = (type) => {
    if (pendingLocations[type]) return pendingLocations[type];
    if (!locationConfirmations[type]) return null;
    const prefix = type === "pickup" ? "pickup" : "dropoff";
    try {
      return {
        ...validateCoordinates(orderDraft?.[`${prefix}_latitude`], orderDraft?.[`${prefix}_longitude`]),
        label: orderDraft?.[`${prefix}_label`] || "",
      };
    } catch {
      return null;
    }
  };
  const locationsToConfirm = unconfirmedLocations(orderDraft, locationConfirmations);
  const mapFieldAliases = {
    pickup: ["pickup_label", "pickup_latitude", "pickup_longitude", "pickup_location"],
    dropoff: ["dropoff_label", "dropoff_latitude", "dropoff_longitude", "dropoff_location"],
  };
  const visibleMissingFields = missingFields.filter((field) => !Object.entries(mapFieldAliases).some(
    ([type, aliases]) => locationConfirmations[type] && aliases.includes(field),
  ));
  const draftIsReady = locationsToConfirm.length === 0
    && validationErrors.length === 0
    && (isReady || (hasTextReadiness && visibleMissingFields.length === 0));
  const statusText = voiceStatusText[language] || voiceStatusText.en;

  return (
    <div className="p-5 md:p-8 bg-gray-50 min-h-screen">
      <DashboardHeader title={t.createCargoTitle || "Create Cargo Request"} subtitle={t.createCargoSubtitle || "Describe your cargo request and complete its details with AI."} role="farmer" defaultName="Kumar" />
      <Link to="/farmer" className="inline-flex items-center gap-1.5 text-xs font-bold text-gray-500 hover:text-green-800 mb-6 transition">
        <ArrowLeft size={16} /><span>{t.backHome || "Back to Dashboard"}</span>
      </Link>

      <div className="max-w-3xl mx-auto bg-white rounded-3xl border border-gray-100 p-6 sm:p-8 shadow-sm">
        <div className="flex items-center gap-3 border-b pb-5">
          <div className="w-10 h-10 rounded-xl bg-green-100 flex items-center justify-center text-green-800"><Sparkles size={20} /></div>
          <div><h2 className="font-bold text-gray-900">Cargo request assistant</h2><p className="text-xs text-gray-500">Continue in English, Tamil, or Sinhala by text or voice.</p></div>
        </div>

        <div className="grid grid-cols-3 gap-2 my-5" aria-label="Conversation language">
          {languageOptions.map((option) => <button key={option.code} type="button" disabled={isBusy} onClick={() => setLanguage(option.code)} aria-pressed={language === option.code} className={`py-2 text-xs font-bold rounded-xl transition disabled:opacity-50 ${language === option.code ? "bg-green-700 text-white" : "bg-gray-100 text-gray-600 hover:bg-gray-200"}`}>{option.label}</button>)}
        </div>

        <section className="mb-6 rounded-2xl border border-gray-200 p-4" aria-label="Pickup and drop-off map selection">
          <div className="mb-4">
            <h3 className="font-bold text-gray-900">Confirm pickup and drop-off on the map</h3>
            <p className="mt-1 text-xs text-gray-600">Choose a location type, click its exact point on the map, enter a label, then confirm it. AI location text is not treated as a map selection.</p>
          </div>
          <div className="grid grid-cols-2 gap-2 mb-3">
            {[{ type: "pickup", label: "Select pickup" }, { type: "dropoff", label: "Select drop-off" }].map((option) => (
              <button key={option.type} type="button" onClick={() => setMapTarget(option.type)} aria-pressed={mapTarget === option.type} className={`rounded-xl px-3 py-2 text-sm font-bold ${mapTarget === option.type ? option.type === "pickup" ? "bg-green-700 text-white" : "bg-red-700 text-white" : "bg-gray-100 text-gray-700"}`}>
                {option.label}
              </button>
            ))}
          </div>
          <p className="mb-2 text-xs text-gray-600">Click the map to place the <strong>{mapTarget === "pickup" ? "green pickup" : "red drop-off"}</strong> marker.</p>
          <div className="overflow-hidden rounded-xl border border-gray-200">
            <LocationPickerMap pickup={mapPoint("pickup")} dropoff={mapPoint("dropoff")} onSelect={onMapSelect} />
          </div>

          <div className="grid md:grid-cols-2 gap-3 mt-4">
            {[{ type: "pickup", title: "Pickup", color: "text-green-800" }, { type: "dropoff", title: "Drop-off", color: "text-red-800" }].map(({ type, title, color }) => {
              const prefix = type === "pickup" ? "pickup" : "dropoff";
              const pending = pendingLocations[type];
              const confirmed = locationConfirmations[type] && !pending;
              const suggestedLabel = orderDraft?.[`${prefix}_label`];
              return <div key={type} className="rounded-xl border border-gray-200 p-3">
                <div className="flex items-center justify-between gap-2">
                  <h4 className={`text-sm font-bold ${color}`}>{title}</h4>
                  {confirmed && <span className="text-[11px] font-semibold text-green-700">Confirmed</span>}
                </div>
                {confirmed ? <>
                  <p className="mt-2 text-sm font-semibold text-gray-900">{orderDraft[`${prefix}_label`]}</p>
                  <p className="text-xs text-gray-600">{orderDraft[`${prefix}_latitude`].toFixed(6)}, {orderDraft[`${prefix}_longitude`].toFixed(6)}</p>
                  <div className="flex gap-2 mt-3">
                    <button type="button" onClick={() => setMapTarget(type)} className="text-xs font-bold text-blue-700 underline">Change on map</button>
                    <button type="button" onClick={() => removeLocation(type)} className="text-xs font-bold text-red-700 underline">Remove</button>
                  </div>
                </> : pending ? <>
                  <p className="mt-2 text-xs text-gray-700">Selected point: {pending.latitude.toFixed(6)}, {pending.longitude.toFixed(6)}</p>
                  <label className="block mt-2 text-xs font-semibold text-gray-600" htmlFor={`${type}-location-label`}>Location label</label>
                  <input id={`${type}-location-label`} value={pending.label} onChange={(event) => setPendingLocations((previous) => ({ ...previous, [type]: { ...previous[type], label: event.target.value } }))} maxLength={255} className="mt-1 w-full rounded-lg border border-gray-200 px-3 py-2 text-sm" placeholder="Enter a place name or landmark" />
                  <div className="flex gap-2 mt-3">
                    <button type="button" onClick={confirmMapLocation} disabled={mapTarget !== type} className="rounded-lg bg-green-700 px-3 py-1.5 text-xs font-bold text-white disabled:opacity-50">Confirm {title.toLowerCase()}</button>
                    <button type="button" onClick={() => setPendingLocations((previous) => ({ ...previous, [type]: null }))} className="rounded-lg border px-3 py-1.5 text-xs font-bold text-gray-700">Cancel</button>
                  </div>
                </> : <>
                  <p className="mt-2 text-xs text-amber-800">{suggestedLabel ? `AI draft mentions “${suggestedLabel}”; select and confirm its exact map point.` : "No confirmed location selected."}</p>
                  <button type="button" onClick={() => setMapTarget(type)} className="mt-2 text-xs font-bold text-blue-700 underline">Choose point on map</button>
                </>}
              </div>;
            })}
          </div>
          {locationsToConfirm.length > 0 && <p className="mt-3 rounded-lg bg-amber-50 p-3 text-sm text-amber-900" role="status">Confirm both pickup and drop-off locations on the map before this draft can be treated as ready. Still needed: {locationsToConfirm.map((type) => type === "pickup" ? "pickup" : "drop-off").join(" and ")}.</p>}
          {locationError && <p className="mt-3 rounded-lg bg-red-50 p-3 text-sm text-red-800" role="alert">{locationError}</p>}
        </section>

        <div className="space-y-3 max-h-[28rem] overflow-y-auto py-2" aria-live="polite">
          {messages.map((item, index) => <div key={`${item.role}-${index}`} className={`rounded-2xl px-4 py-3 text-sm whitespace-pre-wrap ${item.role === "user" ? "ml-8 bg-green-700 text-white" : item.role === "transcript" ? "mx-4 border border-blue-100 bg-blue-50 text-gray-700 italic" : "mr-8 bg-gray-100 text-gray-800"}`}>
            {item.role === "transcript" && <span className="block text-[10px] not-italic font-bold uppercase text-blue-700 mb-1">Transcription</span>}{item.text}
          </div>)}
          {isLoading && <p className="text-sm text-gray-500" role="status">{language === "ta" ? "பதில் தயாராகிறது…" : language === "si" ? "පිළිතුර සකස් කරමින්…" : "AI is preparing a response…"}</p>}
        </div>

        {aiError && <div role="alert" className="mt-4 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-800">{aiError}</div>}

        <form onSubmit={handleConversationSubmit} className="flex gap-2 mt-5">
          <label className="sr-only" htmlFor="order-message">Describe your cargo request</label>
          <textarea id="order-message" value={message} onChange={(event) => setMessage(event.target.value)} placeholder={language === "ta" ? "உங்கள் சரக்கு கோரிக்கையை எழுதுங்கள்…" : language === "si" ? "ඔබගේ භාණ්ඩ ඉල්ලීම ලියන්න…" : "Describe what you need to transport…"} rows={2} maxLength={20000} required disabled={isBusy} className="min-w-0 flex-1 resize-y border border-gray-200 rounded-xl px-4 py-3 text-sm outline-none focus:ring-2 focus:ring-green-600 disabled:bg-gray-50" />
          <button type="submit" disabled={isBusy || !message.trim()} className="self-end rounded-xl bg-green-700 p-3 text-white hover:bg-green-800 disabled:opacity-50" aria-label="Send message"><Send size={18} /></button>
        </form>

        <section className="mt-5 rounded-2xl border border-gray-200 p-4" aria-label="Voice request">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div><h3 className="font-bold text-gray-900">Voice request</h3><p className="text-xs text-gray-500">Record a message and send it to the AI Agent.</p></div>
            <button type="button" onClick={voiceStatus === "recording" ? stopRecording : startRecording} disabled={isLoading || isVoiceBusy && voiceStatus !== "recording"} className={`inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-bold text-white disabled:opacity-50 ${voiceStatus === "recording" ? "bg-red-600 hover:bg-red-700" : "bg-green-700 hover:bg-green-800"}`}>
              {voiceStatus === "recording" ? <Square size={16} /> : <Mic size={16} />}{voiceStatus === "recording" ? "Stop recording" : "Record voice"}
            </button>
          </div>
          {isVoiceBusy && <p className="mt-3 text-sm text-gray-700" role="status">{statusText[voiceStatus]}</p>}
          {voiceStatus === "success" && <p className="mt-3 text-sm text-green-800" role="status">{statusText.success}</p>}
          {voiceError && <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-800" role="alert"><span>{voiceError}</span>{recordedAudio && <button type="button" onClick={() => uploadRecordedAudio(recordedAudio)} className="rounded-lg border border-red-300 px-3 py-1.5 font-bold hover:bg-red-100">Retry upload</button>}</div>}
        </section>

        {(orderDraft || missingFields.length > 0 || isReady) && <section className="mt-6 rounded-2xl border border-gray-200 p-4" aria-label="Order draft status">
          <div className="flex items-center justify-between gap-3"><h3 className="font-bold text-gray-900">Order draft</h3><span className={`text-xs font-bold px-2.5 py-1 rounded-full ${draftIsReady ? "bg-green-100 text-green-800" : "bg-amber-100 text-amber-800"}`}>{draftIsReady ? "Ready for review" : "More details needed"}</span></div>
          {draftFields.length > 0 && <dl className="grid sm:grid-cols-2 gap-3 mt-4 text-sm">{draftFields.map(([label, value]) => <div key={label}><dt className="text-xs text-gray-500">{label}</dt><dd className="font-medium text-gray-900">{value}</dd></div>)}</dl>}
          {visibleMissingFields.length > 0 && <div className="mt-4"><p className="text-xs font-semibold text-gray-600">Missing fields</p><ul className="list-disc list-inside text-sm text-amber-800">{visibleMissingFields.map((field) => <li key={field}>{field.replaceAll("_", " ")}</li>)}</ul></div>}
          {validationErrors.length > 0 && <ul className="mt-3 list-disc list-inside text-sm text-red-700">{validationErrors.map((error) => <li key={error}>{error}</li>)}</ul>}
          {orderDraft && <p className="mt-3 text-xs text-gray-500">{draftIsReady ? <><CheckCircle2 className="inline mr-1 text-green-700" size={14} />Details are ready. Order publishing will be connected in a later phase.</> : "Your draft is retained across text and voice turns."}</p>}
        </section>}
      </div>
    </div>
  );
}
