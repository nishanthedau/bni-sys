if (getToken()) {
  location.replace("/");
}

const form = document.getElementById("login-form");
const errorBox = document.getElementById("error-box");
const submitBtn = document.getElementById("login-btn");

form.addEventListener("submit", (event) => {
  event.preventDefault();
  errorBox.classList.add("hidden");
  submitBtn.disabled = true;
  submitBtn.textContent = "Signing in…";

  const payload = {
    member_number: form.member_number.value.trim(),
    password: form.password.value,
  };

  api("/api/auth/login", { method: "POST", body: payload })
    .then((data) => {
      setToken(data.token);
      location.replace(data.user.role === "admin" ? "/admin" : "/");
    })
    .catch((err) => {
      errorBox.textContent = err.message;
      errorBox.classList.remove("hidden");
    })
    .finally(() => {
      submitBtn.disabled = false;
      submitBtn.textContent = "Sign in";
    });
});
