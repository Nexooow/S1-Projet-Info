const form = document.querySelector("#register-form");

form.addEventListener("submit", async (e) => {
    e.preventDefault();

    const nom = document.querySelector("#nom").value;
    const prenom = document.querySelector("#prenom").value;
    const email = document.querySelector("#email").value;
    const password = document.querySelector("#password").value;

    const res = await fetch("/api/auth/register", {
        method: "POST",
        headers: { 
            "Content-Type": "application/json" 
        },
        body: JSON.stringify({
            nom,
            prenom,
            email,
            password
        })
    });

    const data = await res.json();

    if (res.ok) {
        alert("Votre compte a bien été créé !")
        window.location.href = "/login.html"; 
    } else {
        alert("Une erreur est survenue");
    }
});
