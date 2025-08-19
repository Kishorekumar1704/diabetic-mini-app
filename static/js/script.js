// Handle "Ask About Your Report" form
document.addEventListener("DOMContentLoaded", function() {
    const chatForm = document.getElementById('chatForm');
    if (chatForm) {
        chatForm.addEventListener('submit', async function(e) {
            e.preventDefault();
            const userMessage = document.getElementById('user_message').value;
            const responseBox = document.getElementById("chat_response");
            responseBox.innerText = "Thinking...";

            try {
                const res = await fetch("/ask", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ message: userMessage })
                });
                const data = await res.json();
                responseBox.innerText = data.reply || data.error || "No response.";
                document.getElementById('user_message').value = '';
            } catch (err) {
                responseBox.innerText = "Error connecting to assistant.";
            }
        });
    }

    // Handle PDF download form
    const downloadForm = document.getElementById("downloadForm");
    if (downloadForm) {
        downloadForm.addEventListener("submit", async function(e) {
            e.preventDefault();
            const payload = {
                result: window.reportData?.result || null,
                explanation: window.reportData?.explanation || null,
                suggestions: window.reportData?.suggestions || [],
                comparison: window.reportData?.comparison || {}
            };

            try {
                const res = await fetch("/result-download", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(payload)
                });
                const blob = await res.blob();
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = "health_report.pdf";
                document.body.appendChild(a);
                a.click();
                a.remove();
            } catch (err) {
                alert("Error generating PDF.");
            }
        });
    }
});
