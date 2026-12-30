const USER_ID = 1;

const popup = document.querySelector("#popup");
const popupText = document.querySelector("#popup-text");
const btnConfirmPopup = document.querySelector("#confirm-popup");
const calendar = document.querySelector("#calendar");

const shortDateFormatter = Intl.DateTimeFormat("fr-FR", {
  weekday: "long",
  day: "numeric",
  month: "short",
});

const longDateFormatter = new Intl.DateTimeFormat("fr-FR", {
  weekday: "long",
  day: "numeric",
  month: "long",
  hour: "numeric",
});

function get_reservation_table(reservations) {
  const res = [...new Array(4)].map(() => new Array(11).fill(false));
  const current_hour = new Date().getHours();

  // date utilisée pour calculer la distance en jour avec une réservation
  const current_date = new Date();
  current_date.setHours(7);

  for (let hour = 8; hour < current_hour && hour <= 18; hour++) {
    res[0][hour - 8] = true;
  }

  reservations.forEach((reservation) => {
    const start = new Date(reservation.date_debut);
    const end = new Date(reservation.date_fin);

    const day_index = Math.floor(
      (start - current_date) / (1000 * 60 * 60 * 24),
    );

    if (day_index < 0 || day_index > 3) return;

    const first_hour = start.getHours();
    const last_hour = end.getHours();

    for (let hour = first_hour; hour <= last_hour; hour++) {
      if (8 <= hour && hour <= 18) res[day_index][hour - 8] = true;
    }
  });

  return res;
}

function render_table(reservation_table) {
  calendar.innerHTML = "";

  for (let date_index = 0; date_index < 4; date_index++) {
    const date = new Date();
    date.setDate(date.getDate() + date_index);

    const dayContainer = document.createElement("div");
    dayContainer.classList.add("day");
    dayContainer.dataset.date = date.toISOString();

    const label = document.createElement("label");
    label.classList.add("day-indicator");

    // slice retire le point rajouté par le formateur
    label.textContent = shortDateFormatter.format(date).slice(0, -1);
    dayContainer.append(label);

    for (let hour = 0; hour < 11; hour++) {
      const btn = document.createElement("button");
      btn.classList.add("btn", "btn-primary");
      btn.dataset.hour = hour + 8;
      btn.textContent = `${hour + 8}h`;

      if (reservation_table[date_index][hour]) btn.disabled = true;

      dayContainer.append(btn);
    }

    calendar.append(dayContainer);
  }
}

async function refresh_table() {
  const res = await fetch("/api/reservations");
  const reservations = (await res.json()).filter(
    ({ statut }) => statut !== "ANNULE",
  );

  const reservation_table = get_reservation_table(reservations);

  render_table(reservation_table);
}

refresh_table();
// recharge le tableau des reservations toutes les 5 minutes
setInterval(refresh_table, 1000 * 60 * 5);

calendar.addEventListener("click", (e) => {
  const btn = e.target;
  const hour = btn.dataset.hour;
  const dateISO = btn.parentElement.dataset.date;

  // on vérifie que l'élément cliqué dans le calendrier est un bouton attendu
  if (!hour || !dateISO) return;

  const date = new Date(dateISO);
  date.setHours(hour);

  const formattedDate = longDateFormatter.format(date);

  popup.dataset.date = date.toISOString();
  popupText.textContent = `Confirmer votre réservation pour ${formattedDate}`;
  popup.showModal();
});

btnConfirmPopup.addEventListener("click", async (e) => {
  const date = new Date(e.target.commandForElement.dataset.date);
  date.setMinutes(0);
  date.setSeconds(0);
  const startDateISO = date.toISOString();
  date.setMinutes(59);
  date.setSeconds(59);
  const endDateISO = date.toISOString();

  const res = await fetch("/api/reservations", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      utilisateur_id: USER_ID,
      date_debut: startDateISO,
      date_fin: endDateISO,
    }),
  });

  if (!res.ok) {
    alert("Impossible de réserver ce créneau");
  }

  refresh_table();
});
