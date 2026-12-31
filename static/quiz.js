function renderQuestion(item) {
  const box = document.createElement("fieldset");
  const heading = document.createElement("legend");
  heading.textContent = item.question;
  box.appendChild(heading);

  const feedback = document.createElement("p");
  const choices = [];

  item.options.forEach((option, index) => {
    const button = document.createElement("button");
    button.type = "button";
    button.style.display = "block";
    button.textContent = `${String.fromCharCode(65 + index)}. ${option}`;
    choices.push(button);
    box.appendChild(button);

    button.onclick = async () => {
      choices.forEach(choice => { choice.disabled = true; });
      feedback.textContent = "Checking answer…";

      try {
        const response = await fetch(`/api/grade/${item.id}`, {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({choice: index})
        });

        if (!response.ok) {
          throw new Error(`Could not check the answer (HTTP ${response.status}).`);
        }

        const result = await response.json();
        feedback.textContent =
          `${result.correct ? "Correct." : "Incorrect."} Article evidence: ${result.evidence}`;
      } catch (error) {
        feedback.textContent = error.message;
        choices.forEach(choice => { choice.disabled = false; });
      }
    };
  });

  box.appendChild(feedback);
  return box;
}