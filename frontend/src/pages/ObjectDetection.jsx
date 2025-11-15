import React, { useState } from "react";

export default function ObjectDetection() {
  const [file, setFile] = useState(null);
  const [resultImg, setResultImg] = useState(null);
  const [detections, setDetections] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleFileChange = (e) => {
    setFile(e.target.files[0]);
    setResultImg(null);
    setDetections([]);
  };

  const handleUpload = async () => {
    if (!file) {
      alert("Please select an image first.");
      return;
    }

    setLoading(true);
    setError("");
    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await fetch("http://localhost:5000/detect", {
        method: "POST",
        body: formData,
      });

      if (!res.ok) throw new Error("Detection failed.");

      const data = await res.json();

      // Use annotated image from backend
      if (data.annotated_image) {
        setResultImg(data.annotated_image);
      }

      // Store detections
      setDetections(data.objects || []);
      setError("");
    } catch (err) {
      console.error(err);
      setError(
        "Failed to detect objects. Make sure backend is running on port 5000."
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col items-center gap-4 p-8 bg-gray-900 min-h-screen text-white">
      <h1 className="text-3xl font-bold mb-4">Object Detection Demo</h1>

      <div className="flex gap-2">
        <input
          type="file"
          accept="image/*"
          onChange={handleFileChange}
          className="px-4 py-2 bg-gray-800 border border-gray-600 rounded-lg"
        />
        <button
          onClick={handleUpload}
          disabled={loading}
          className="px-6 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg disabled:opacity-50"
        >
          {loading ? "Detecting..." : "Upload & Detect"}
        </button>
      </div>

      {error && <p className="text-red-500 text-center">{error}</p>}

      {resultImg && (
        <div className="mt-4 max-w-4xl w-full">
          <h2 className="text-xl font-semibold mb-2">Detected Result</h2>
          <img
            src={resultImg}
            alt="Detected result"
            className="rounded-lg shadow-lg w-full h-auto border border-gray-600"
          />
        </div>
      )}

      {detections.length > 0 && (
        <div className="mt-4 max-w-4xl w-full">
          <h2 className="text-xl font-semibold mb-3">
            Detections ({detections.length})
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {detections.map((det, idx) => (
              <div
                key={idx}
                className="p-4 bg-gray-800 rounded-lg border border-gray-700"
              >
                <p className="font-semibold text-blue-400">{det.class}</p>
                <p className="text-sm text-gray-300">
                  Confidence: {(det.confidence * 100).toFixed(1)}%
                </p>
                <p className="text-xs text-gray-400 mt-1">
                  Position: ({det.box.x}, {det.box.y}) | Size:{" "}
                  {det.box.width}x{det.box.height}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
