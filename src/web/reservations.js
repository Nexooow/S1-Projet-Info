const USER_ID = 1;

const future_table = document.querySelector("#future-table");
const history_table = document.querySelector("#history-table");

const shortDateFormatter = Intl.DateTimeFormat("fr-FR", {
  weekday: "long",
  day: "numeric",
  month: "short",
});

async function refresh_tables() {
  const res = await fetch("/api/reservations");
  const json = await res.json();

  const reservations = json.filter(
    ({ utilisateur_id, statut }) =>
      utilisateur_id === USER_ID && statut !== "ANNULE",
  );

  const current_date = new Date().toISOString();

  const future_table_data = [];
  const history_table_data = [];
  reservations.forEach((reserv) => {
    if (reserv.date_fin > current_date) {
      future_table_data.push(reserv);
    } else {
      history_table_data.push(reserv);
    }
  });

  // pour les futures réservations on veut d'abord le plus proche
  // pour les anciennes réservations on veut d'abord le plus récent
  future_table_data.sort((a, b) => (a.date_debut < b.date_debut ? -1 : 1));
  render_table(future_table_data, future_table, true);

  if (history_table.innerHTML === "") {
    history_table_data.sort((a, b) => (a.date_debut < b.date_debut ? 1 : -1));
    render_table(history_table_data, history_table);
  }
}

function render_table(table_data, table, del_button = false) {
  if (table_data.length === 0) {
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

  table_data.forEach(({ date_debut, id }) => {
    const tr = document.createElement("tr");

    const date = new Date(date_debut);
    const date_indicator = shortDateFormatter.format(date).slice(0, -1);
    const hour = `${date.getHours()}h`;
    const lieu = "Jussieu";

    tr.innerHTML = `
<td>${date_indicator}</td>
<td>${hour}</td>
<td>${lieu}</td>
    `;

    if (del_button) {
      tr.innerHTML += `
<td>
  <button title="annuler la réservation" data-id="${id}" data-title="annuler la réservation" class="btn btn-icon btn-danger">
    <img src="assets/trash.svg">
  </button>
</td>
        `;
    }

    tbody.append(tr);
  });
}

refresh_tables();

future_table.addEventListener("click", async (e) => {
  // si l'image est cliquée au lieu du bouton il faut remonter jusqu'à lui
  const reserv_id = e.target.dataset.id ?? e.target.parentElement.dataset.id;

  if (!reserv_id) return;

  const res = await fetch(`/api/reservations/${reserv_id}`, {
    method: "DELETE",
  });

  if (!res.ok) alert("Impossible d'annuler ce créneau");

  refresh_tables();
});
