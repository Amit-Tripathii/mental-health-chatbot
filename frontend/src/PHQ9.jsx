import React, { useState } from "react";
import axios from "axios";
import { ClipboardList, Brain, CheckCircle } from "lucide-react";
import "./modal.css";
import { API_BASE_URL } from "./api";

function PHQ9({ onClose }) {
  const [answers, setAnswers] = useState(Array(9).fill(null));
  const [result, setResult] = useState(null);

  const questions = [
    "Little interest or pleasure in doing things",
    "Feeling down, depressed, or hopeless",
    "Trouble falling or staying asleep, or sleeping too much",
    "Feeling tired or having little energy",
    "Poor appetite or overeating",
    "Feeling bad about yourself or that you are a failure",
    "Trouble concentrating on things",
    "Moving or speaking slowly, or being fidgety/restless",
    "Thoughts that you would be better off dead or of hurting yourself",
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
      const res = await axios.post(`${API_BASE_URL}/phq9`, {
        user_id: "user123",
        answers,
      });
      setResult(res.data);
    } catch {
      alert("Error submitting PHQ-9.");
    }
  };

  return (
    <div className="modal">
      <div className="modal-content">
        <div className="modal-header">
          <ClipboardList size={22} style={{ marginRight: 8 }} />
          <h3>PHQ-9 Depression Assessment</h3>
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
            <h4>Your PHQ-9 Score: {result.score}</h4>
            <p>Severity: <strong>{result.severity}</strong></p>
            <p>{result.recommendation}</p>
            <button onClick={onClose}>Done</button>
          </div>
        )}
      </div>
    </div>
  );
}

export default PHQ9;
