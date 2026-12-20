
document.getElementById("loginForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const errBox = document.getElementById("errBox");
  errBox.textContent = "";
  const username = document.getElementById("username").value;
  const password = document.getElementById("password").value;
  try {
    const res = await fetch("/api/v1/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
    if (!res.ok) {
      const data = await res.json();
      errBox.textContent = data.detail || "Login failed.";
      return;
    }
    window.location.href = "/";
  } catch (err) {
    errBox.textContent = "Server unreachable. Start uvicorn first.";
  }
});
