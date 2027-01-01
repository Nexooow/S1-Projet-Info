const currentUserID = +localStorage.getItem("user_id");
const accessToken = localStorage.getItem("access_token");
const tokenHeaders = {
  Authorization: `Bearer ${accessToken}`,
};

const popup = document.querySelector("#popup");
const btnConfirmPopup = document.querySelector("#confirm-popup");
const popupText = document.querySelector("#popup-text");
const noReservPage = document.querySelector("#no-reserv-page");
const reservPage = document.querySelector("#reserv-page");
const futureTable = document.querySelector("#future-table");
const historyTable = document.querySelector("#history-table");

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

async function refreshTables() {
  const res = await fetch("/api/reservations", {
    headers: tokenHeaders,
  });
  const json = await res.json();

  // si la requete échoue, l'utilisateur n'est pas connecté
  // on le renvoie sur la page de connection
  // utiliser replace empeche de revenir à cette page avec l'historique
  if (!res.ok) window.location.replace("/login.html");

  const reservations = json.filter(
    ({ utilisateur_id: userID }) => userID === currentUserID,
  );

  const currentDate = new Date().toISOString();

  const futureTableData = [];
  const historyTableData = [];
  reservations.forEach((reserv) => {
    const { date_fin: endDate } = reserv;
    if (endDate > currentDate) {
      futureTableData.push(reserv);
    } else {
      historyTableData.push(reserv);
    }
  });

  // pour les futures réservations on veut d'abord le plus proche
  // pour les anciennes réservations on veut d'abord le plus récent
  futureTableData.sort((a, b) => (a.date_debut < b.date_debut ? -1 : 1));
  renderTable(futureTableData, futureTable, true);

  if (historyTable.innerHTML === "") {
    historyTableData.sort((a, b) => (a.date_debut < b.date_debut ? 1 : -1));
    renderTable(historyTableData, historyTable);
  }

  return reservations.length === 0;
}

function renderTable(tableData, table, delBtn = false) {
  if (tableData.length === 0) {
    table.innerHTML = "";
    return;
  }

  table.innerHTML = `
<thead>
  <tr>
    <th>date</th>
    <th>heure</th>
    <th>lieu</th>
  </tr>
</thead>
  `;

  const tbody = document.createElement("tbody");
  table.append(tbody);

  tableData.forEach(({ date_debut: startDate, id }) => {
    const tr = document.createElement("tr");

    const date = new Date(startDate);
    const dateIndicator = shortDateFormatter.format(date).slice(0, -1);
    const hour = `${date.getHours()}h`;
    const lieu = "Jussieu";

    tr.innerHTML = `
<td>${dateIndicator}</td>
<td>${hour}</td>
<td>${lieu}</td>
    `;

    if (delBtn) {
      tr.innerHTML += `
<td>
  <button
      title="annuler la réservation"
      data-date="${date.toISOString()}"
      data-id="${id}"
      data-title="annuler la réservation"
      class="btn btn-icon btn-danger"
  >
     <picture>
        <source srcset="assets/trash_dark.svg" media="(prefers-color-scheme: dark)">
        <img src="assets/trash.svg">
      </picture>
  </button>
</td>
        `;
    }
    tbody.append(tr);
  });
}

(async () => {
  const isEmpty = await refreshTables();

  if (isEmpty) {
    noReservPage.hidden = false;
  } else {
    reservPage.hidden = false;
  }
})();

futureTable.addEventListener("click", async (e) => {
  // si l'image est cliquée au lieu du bouton il faut remonter jusqu'à lui
  const reservID =
    e.target.dataset.id ??
    e.target.parentElement.dataset.id ??
    e.target.parentElement.parentElement.dataset.id;
  const dateISO =
    e.target.dataset.date ??
    e.target.parentElement.dataset.date ??
    e.target.parentElement.parentElement.dataset.date;

  if (!reservID) return;

  const date = new Date(dateISO);
  const formattedDate = longDateFormatter.format(date);

  popup.showModal();

  popup.dataset.id = reservID;
  popupText.textContent = `Confirmez l'annulation votre réservation pour ${formattedDate}`;
});

btnConfirmPopup.addEventListener("click", async (e) => {
  const id = e.target.commandForElement.dataset.id;

  const res = await fetch(`/api/reservations/${id}`, {
    method: "DELETE",
    headers: tokenHeaders,
  });

  if (!res.ok) {
    alert("Impossible d'annuler ce créneau");
  }

  refreshTables();
});
