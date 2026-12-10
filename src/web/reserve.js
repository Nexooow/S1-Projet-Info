const popup = document.querySelector("#popup");
const popupText = document.querySelector("#popup-text");
const calendar = document.querySelector("#calendar");

calendar.addEventListener("click", (e) => {
  // on vérifie que l'élément cliqué dans le calendrier est un bouton attendu
  if (!e.target.classList.contains("hour")) return;

  const btn = e.target;
  const hour = btn.dataset.hour;
  const date = btn.parentElement.dataset.date;

  popupText.textContent = `Confirmer votre réservation pour ${date} à ${hour}h`;
  popup.showModal();
});
