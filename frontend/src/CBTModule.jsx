import React, { useEffect, useState } from "react";
import axios from "axios";
import { Wind, Sun, MessageSquareText, ArrowRight, CheckCircle } from "lucide-react";
import "./modal.css";
import { API_BASE_URL } from "./api";

const ICONS = {
  breathing: <Wind size={22} style={{ marginRight: 8 }} />,
  behavioral_activation: <Sun size={22} style={{ marginRight: 8 }} />,
  cognitive_restructuring: <MessageSquareText size={22} style={{ marginRight: 8 }} />,
};

function CBTModule({ moduleName, onClose }) {
  const [steps, setSteps] = useState([]);
  const [index, setIndex] = useState(0);

  useEffect(() => {
    const fetchModule = async () => {
      try {
        const res = await axios.get(`${API_BASE_URL}/cbt/${moduleName}`);
        setSteps(res.data.steps);
      } catch {
        alert("Error loading CBT module.");
      }
    };
    fetchModule();
  }, [moduleName]);

  const handleNext = async () => {
    await axios.post(`${API_BASE_URL}/cbt/${moduleName}/progress`, {
      user_id: "user123",
      step_index: index,
    });

    if (index < steps.length - 1) setIndex(index + 1);
    else alert("✅ You've completed this exercise!");
  };

  return (
    <div className="modal">
      <div className="modal-content">
        <div className="modal-header">
          {ICONS[moduleName] || <Wind size={22} style={{ marginRight: 8 }} />}
          <h3>CBT Exercise</h3>
        </div>

        {steps.length > 0 ? (
          <div className="cbt-step">
            <p>
              Step {index + 1} of {steps.length}
            </p>
            <h4>{steps[index]}</h4>

            <div className="modal-actions">
              <button onClick={handleNext}>
                {index < steps.length - 1 ? (
                  <>
                    Next <ArrowRight size={16} style={{ marginLeft: 4 }} />
                  </>
                ) : (
                  <>
                    <CheckCircle size={16} style={{ marginLeft: 4 }} />
                    Done
                  </>
                )}
              </button>
              <button onClick={onClose}>Close</button>
            </div>
          </div>
        ) : (
          <p>Loading module...</p>
        )}
      </div>
    </div>
  );
}

export default CBTModule;
