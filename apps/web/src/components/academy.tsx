"use client";

import { useState } from "react";

const lessons = [
  { question: "A model fits in VRAM. What does this establish?",
    options: ["Verified execution speed", "A conditional memory fit", "Guaranteed model quality"],
    correct: 1, explanation: "Runtime, artifact, driver, and workload compatibility still need review." },
  { question: "What should you do when KV geometry is missing?",
    options: ["Assume it from the model name", "Use zero bytes", "Keep the estimate unknown"],
    correct: 2, explanation: "Unknown metadata is a reason to investigate, not to invent a value." },
  { question: "What power value belongs in a whole-system electricity estimate?",
    options: ["Average system power for the workload", "GPU marketing name", "The GPU limit alone"],
    correct: 0, explanation: "A power limit is not an observation of average system consumption." },
  { question: "What can a synthetic teaching example establish?",
    options: ["A real benchmark", "How the analytical method behaves", "A verified buying recommendation"],
    correct: 1, explanation: "Synthetic examples teach the method; they do not establish actual performance." },
];

export function Academy() {
  const [answers, setAnswers] = useState<Record<number, number>>({});
  return (
    <details className="literacy-guide">
      <summary>AI Hardware Academy — check your understanding</summary>
      <p className="hint">Four short learning exercises. Answers stay in this browser session;
        there is no account, score certification or submission.</p>
      {lessons.map((lesson, index) => (
        <fieldset key={index} className="academy-question">
          <legend>{index + 1}. {lesson.question}</legend>
          {lesson.options.map((option, optionIndex) => (
            <label key={option} className="check">
              <input type="radio" name={`academy-${index}`}
                checked={answers[index] === optionIndex}
                onChange={() => setAnswers((previous) => ({ ...previous, [index]: optionIndex }))} />
              {option}
            </label>
          ))}
          {answers[index] !== undefined && (
            <p role="status">{answers[index] === lesson.correct ? "Correct. " : "Review this concept. "}
              {lesson.explanation}</p>
          )}
        </fieldset>
      ))}
      <p>{Object.keys(answers).length} of {lessons.length} exercises explored.</p>
      <button type="button" onClick={() => setAnswers({})}>Reset learning exercises</button>
    </details>
  );
}
