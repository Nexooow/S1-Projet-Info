const form = document.querySelector("#login-form");

form.addEventListener("submit", async (e) => {
    e.preventDefault();

    const email = document.querySelector("#email").value;
    const password = document.querySelector("#password").value;

    const res = await fetch("/api/auth/login", {
        method: "POST",
        headers: { 
            "Content-Type": "application/json" 
        },
        body: JSON.stringify({
            email,
            password
        })
    });

    const data = await res.json();

    if (res.ok) {
        localStorage.setItem("user_id", data.user_id);
        window.location.href = "/reservations.html"; 
    } else {
        alert("Une erreur est survenue");
    }
});
