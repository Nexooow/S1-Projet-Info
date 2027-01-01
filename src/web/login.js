const form = document.querySelector("#login-form");

// permet de se déconnecter en en chargant /login.html
localStorage.setItem("access_token", "");

form.addEventListener("submit", async (e) => {
  e.preventDefault();

  const email = document.querySelector("#email").value;
  const password = document.querySelector("#password").value;

  const res = await fetch("/api/auth/login", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      email,
      password,
    }),
  });

  const { user_id, access_token } = await res.json();

  if (res.ok) {
    localStorage.setItem("user_id", user_id);
    localStorage.setItem("access_token", access_token);
    window.location.href = "/reservations.html";
  } else {
    alert("Une erreur est survenue");
  }
});
