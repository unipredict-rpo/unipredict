async function loadLeaderboard() {
  const page = document.getElementById("leaderboard");

  if (!page || page.dataset.preview === "true") return;

  const table = document.getElementById("rank-rows");
  const personal = document.getElementById("rank-personal");
  const error = document.getElementById("rank-error");

  const faculties = page.dataset.group === "faculties";
  const period = page.dataset.period;
  const isAdmin = page.dataset.admin === "true";

  function escapeHtml(value) {
    const element = document.createElement("span");
    element.textContent = value ?? "";
    return element.innerHTML.replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }

  function profitClass(value) {
    return value > 0 ? "positive" : value < 0 ? "negative" : "";
  }

  function signed(value) {
    return (value > 0 ? "+" : "") + value;
  }

  function points(row) {
    return `
      <strong class="rank-points">
        ${Number(row.points).toLocaleString("sl-SI")} TUM
      </strong>
      <span class="rank-profit ${profitClass(row.profit)}">
        (${signed(row.profit)})
      </span>
    `;
  }

  function average(row) {
    const value = Number(row.average_profit);

    return `
      <strong class="rank-profit ${profitClass(value)}">
        ${value > 0 ? "+" : ""}${value.toLocaleString("sl-SI", {
          minimumFractionDigits: 2,
          maximumFractionDigits: 2
        })} TUM
      </strong>
    `;
  }

  function studentRow(row, mine) {
    return `
      <tr ${mine ? 'class="rank-me"' : ""}>
        <td>
          <span class="rank-place place-${Number(row.rank)}">
            ${Number(row.rank)}
          </span>
        </td>

        <th scope="row">
          <div class="rank-person">
            <span class="rank-avatar" aria-hidden="true">
              ${escapeHtml(row.username.slice(0, 2).toUpperCase())}
            </span>

            <div class="rank-identity">
              ${escapeHtml(row.username)}
              ${mine ? "<small>Ti</small>" : ""}
              <span>${escapeHtml(row.faculty_short_name)}</span>
            </div>
          </div>
        </th>

        <td>${escapeHtml(row.faculty_short_name)}</td>
        <td>${points(row)}</td>
      </tr>
    `;
  }

  function facultyRow(row, mine) {
    return `
      <tr ${mine ? 'class="rank-me"' : ""}>
        <td>
          <span class="rank-place place-${Number(row.rank)}">
            ${Number(row.rank)}
          </span>
        </td>

        <th scope="row">
          <abbr title="${escapeHtml(row.faculty_name)}">
            ${escapeHtml(row.faculty_short_name)}
          </abbr>

          <small>${escapeHtml(row.faculty_name)}</small>

          <small class="faculty-count">
            Aktivni: ${Number(row.active_students)}
          </small>
        </th>

        <td>${Number(row.active_students)}</td>
        <td>${average(row)}</td>
      </tr>
    `;
  }

  function studentSummary(row) {
    return `
      <div class="rank-summary">
        <strong>Tvoja uvrstitev</strong>
        <b>#${Number(row.rank)}</b>

        <div class="rank-person">
          <span class="rank-avatar" aria-hidden="true">
            ${escapeHtml(row.username.slice(0, 2).toUpperCase())}
          </span>

          <div>
            <strong>${escapeHtml(row.username)}</strong>
            <small>${escapeHtml(row.faculty_short_name)}</small>
          </div>
        </div>

        <div>${points(row)}</div>
      </div>
    `;
  }

  function facultySummary(row) {
    return `
      <div class="rank-summary">
        <strong>Tvoja fakulteta</strong>
        <b>#${Number(row.rank)}</b>

        <div class="rank-person">
          <i data-lucide="landmark"></i>
          <strong>${escapeHtml(row.faculty_short_name)}</strong>
        </div>

        <div>${average(row)}</div>
      </div>
    `;
  }

  try {
    const rows = faculties
      ? await getFacultyLeaderboard()
      : await getStudentLeaderboard(period);

    let profile = null;
    let stats = null;

    if (!isAdmin) {
      profile = await getProfile();

      if (!faculties) {
        const response = await fetch("/api/profile/statistics");

        if (!response.ok) {
          throw new Error("Pridobivanje statistike ni uspelo.");
        }

        stats = await response.json();
      }
    }

    function isMine(row) {
      if (!profile) return false;

      return faculties
        ? row.faculty_id === profile.faculty_id
        : row.user_id === profile.id;
    }

    const myRow = rows.find(isMine);

    if (rows.length === 0) {
      const message = faculties || period === "season"
        ? "Za to sezono še ni rezultatov."
        : "Za ta teden še ni rezultatov.";

      table.innerHTML = `
        <tr><td colspan="4">${message}</td></tr>
      `;
    } else {
      table.innerHTML = rows.map(row =>
        faculties
          ? facultyRow(row, isMine(row))
          : studentRow(row, isMine(row))
      ).join("");
    }

    personal.innerHTML = "";

    if (myRow) {
      personal.innerHTML = faculties
        ? facultySummary(myRow)
        : studentSummary(myRow);
    }

    if (!isAdmin && rows.length > 0) {
      if (faculties && !myRow && profile.faculty_id !== null) {
        personal.insertAdjacentHTML("beforeend", `
          <p class="rank-notice">
            Tvoja fakulteta v tej sezoni še ni uvrščena.
          </p>
        `);
      }

      if (!faculties && stats && stats.total_predictions === 0) {
        personal.insertAdjacentHTML("beforeend", `
          <p class="rank-notice">
            Nisi še oddal nobene napovedi.
            Na lestvici imaš začetne točke.
          </p>
        `);
      }
    }

    window.lucide?.createIcons();

  } catch (err) {
    table.innerHTML = "";
    personal.innerHTML = "";

    error.textContent = err.message || "Nalaganje lestvice ni uspelo.";
    error.hidden = false;
  }
}

loadLeaderboard();