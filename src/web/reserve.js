const currentUserID = 1;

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

function getReservationTable(reservations) {
  const res = [...new Array(4)].map(() => new Array(11).fill(false));
  const currentHour = new Date().getHours();

  // date utilisée pour calculer la distance en jour avec une réservation
  const currentDate = new Date();
  currentDate.setHours(7);

  for (let hour = 8; hour < currentHour && hour <= 18; hour++) {
    res[0][hour - 8] = true;
  }

  reservations.forEach((reservation) => {
    const start = new Date(reservation.date_debut);
    const end = new Date(reservation.date_fin);

    const dayIndex = Math.floor((start - currentDate) / (1000 * 60 * 60 * 24));

    if (dayIndex < 0 || dayIndex > 3) return;

    const firstHour = start.getHours();
    const lastHour = end.getHours();

    for (let hour = firstHour; hour <= lastHour; hour++) {
      if (8 <= hour && hour <= 18) res[dayIndex][hour - 8] = true;
    }
  });

  return res;
}

function renderTable(reservationTable) {
  calendar.innerHTML = "";

  for (let dateIndex = 0; dateIndex < 4; dateIndex++) {
    const date = new Date();
    date.setDate(date.getDate() + dateIndex);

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

      if (reservationTable[dateIndex][hour]) btn.disabled = true;

      dayContainer.append(btn);
    }

    calendar.append(dayContainer);
  }
}

async function refreshTable() {
  const res = await fetch("/api/reservations");
  const reservations = (await res.json()).filter(
    ({ statut }) => statut !== "ANNULE",
  );

  const reservationTable = getReservationTable(reservations);

  renderTable(reservationTable);
}

refreshTable();
// recharge le tableau des reservations toutes les 5 minutes
setInterval(refreshTable, 1000 * 60 * 5);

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
  popupText.textContent = `Confirmez votre réservation pour ${formattedDate} pour 1 h`;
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
      utilisateur_id: currentUserID,
      date_debut: startDateISO,
      date_fin: endDateISO,
    }),
  });

  if (!res.ok) {
    alert("Impossible de réserver ce créneau");
  }

  refreshTable();
});
