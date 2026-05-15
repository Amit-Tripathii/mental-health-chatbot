import React, { useState } from "react";
import axios from "axios";
import { Activity, CheckCircle } from "lucide-react";
import "./modal.css";
import { API_BASE_URL } from "./api";

function GAD7({ onClose }) {
  const [answers, setAnswers] = useState(Array(7).fill(null));
  const [result, setResult] = useState(null);

  const questions = [
    "Feeling nervous, anxious, or on edge",
    "Not being able to stop or control worrying",
    "Worrying too much about different things",
    "Trouble relaxing",
    "Being so restless that it is hard to sit still",
    "Becoming easily annoyed or irritable",
    "Feeling afraid as if something awful might happen",
  ];

  const options = [
    "Not at all (0)",
    "Several days (1)",
    "More than half the days (2)",
    "Nearly every day (3)",
  ];

  const handleSubmit = async () => {
    if (answers.includes(null)) {
      alert("Please answer all questions.");
      return;
    }

    try {
      const res = await axios.post(`${API_BASE_URL}/gad7`, {
        user_id: "user123",
        answers,
      });
      setResult(res.data);
    } catch {
      alert("Error submitting GAD-7.");
    }
  };

  return (
    <div className="modal">
      <div className="modal-content">
        <div className="modal-header">
          <Activity size={22} style={{ marginRight: 8 }} />
          <h3>GAD-7 Anxiety Assessment</h3>
        </div>

        {!result ? (
          <div>
            {questions.map((q, i) => (
              <div key={i} className="question-block">
                <p>
                  <strong>Q{i + 1}:</strong> {q}
                </p>
                <select
                  value={answers[i] ?? ""}
                  onChange={(e) => {
                    const newAnswers = [...answers];
                    newAnswers[i] = parseInt(e.target.value);
                    setAnswers(newAnswers);
                  }}
                >
                  <option value="">Select one</option>
                  {options.map((o, j) => (
                    <option key={j} value={j}>
                      {o}
                    </option>
                  ))}
                </select>
              </div>
            ))}

            <div className="modal-actions">
              <button onClick={handleSubmit}>Submit</button>
              <button onClick={onClose}>Close</button>
            </div>
          </div>
        ) : (
          <div className="result-block">
            <CheckCircle size={36} color="#22c55e" />
            <h4>Your GAD-7 Score: {result.score}</h4>
            <p>Severity: <strong>{result.severity}</strong></p>
            <p>{result.recommendation}</p>
            <button onClick={onClose}>Done</button>
          </div>
        )}
      </div>
    </div>
  );
}

export default GAD7;
