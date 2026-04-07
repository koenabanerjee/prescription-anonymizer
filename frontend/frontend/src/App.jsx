import { useState } from "react";
import axios from "axios";

function App() {
  const [files, setFiles] = useState(null);
  const [message, setMessage] = useState("");

  const handleFileChange = (e) => {
    setFiles(e.target.files);
  };

  const handleUpload = async () => {
    if (!files || files.length === 0) {
      alert("Please select files");
      return;
    }

    const formData = new FormData();

    for (let i = 0; i < files.length; i++) {
      formData.append("files", files[i]); // ✅ correct key
    }

    try {
      setMessage("Processing...");

      const res = await axios.post(
        "http://127.0.0.1:8000/upload/",
        formData,
        {
          headers: {
            "Content-Type": "multipart/form-data",
          },
        }
      );

      setMessage("✅ Done! Check outputs folder.");
      console.log(res.data);

    } catch (error) {
      console.error(error);
      setMessage("❌ Error occurred");
    }
  };

  return (
    <div style={{ textAlign: "center", marginTop: "50px" }}>
      <h1>🩺 Prescription Anonymizer</h1>

      <input
        type="file"
        multiple
        accept="image/*"
        onChange={handleFileChange}
      />

      <br /><br />

      <button onClick={handleUpload}>
        Upload & Anonymize
      </button>

      <p>{message}</p>
    </div>
  );
}

export default App;