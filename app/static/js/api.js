async function getCsrfToken() {
  const response = await fetch("/api/auth/csrf");

  if (!response.ok) {
    throw new Error("Pridobivanje varnostnega žetona ni uspelo.");
  }

  const data = await response.json();
  return data.csrf_token;
}

async function authRequest(url, data) {
  const token = await getCsrfToken();

  const response = await fetch(url, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": token
    },
    body: JSON.stringify(data)
  });

  const result = await response.json();

  if (!response.ok) {
    throw new Error(result.error || "Prišlo je do napake.");
  }

  return result;
}

async function predictionRequest(eventId, payload) {
  const token = await getCsrfToken();

  const response = await fetch(`/api/events/${eventId}/prediction`, {
    method: "PUT",
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": token
    },
    body: JSON.stringify(payload)
  });

  if (response.status >= 500) {
    throw new Error("Potrditve napovedi ni bilo mogoče pridobiti.");
  }

  const result = await response.json();

  if (!response.ok) {
    return {
      success: false,
      error: result.error || "Oddaja napovedi ni uspela."
    };
  }

  return {
    success: true,
    balance: result.balance ?? null
  };
}

async function getEvents(categoryId = null) {
  let url = "/api/events";

  if (categoryId !== null) {
    url += "?category=" + encodeURIComponent(categoryId);
  }

  const response = await fetch(url);
  const result = await response.json();

  if (!response.ok) {
    throw new Error(result.error || "Pridobivanje dogodkov ni uspelo.");
  }

  return result;
}

async function getEventDetails(eventId) {
  const response = await fetch(`/api/events/${eventId}`);
  const result = await response.json();

  if (!response.ok) {
    throw new Error(result.error || "Pridobivanje podrobnosti dogodka ni uspelo.");
  }

  return result;
}
async function adminRequest(url, method, data = null) {
  const token = await getCsrfToken();

  const options = {
    method: method,
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": token
    }
  };

  if (data !== null) {
    options.body = JSON.stringify(data);
  }

  const response = await fetch(url, options);

  const result = await response.json().catch(() => null);

  if (!response.ok) {
    throw new Error(result?.error || "Dejanje ni uspelo.");
  }

  return result;
}

async function createEvent(data) {
  return adminRequest("/api/events", "POST", data);
}

async function updateEvent(eventId, data) {
  return adminRequest(`/api/events/${eventId}`, "PATCH", data);
}

async function deleteEvent(eventId) {
  return adminRequest(`/api/events/${eventId}`, "DELETE");
}

async function setEventResult(eventId, data) {
  return adminRequest(`/api/events/${eventId}/result`, "PUT", data);
}

async function cancelEvent(eventId) {
  return adminRequest(`/api/events/${eventId}/cancel`, "POST");
}
async function getProfile() {
  const response = await fetch("/api/profile");
  const result = await response.json();

  if (!response.ok) {
    throw new Error(result.error || "Pridobivanje profila ni uspelo.");
  }

  return result;
}

async function updateProfile(data) {
  const token = await getCsrfToken();

  const response = await fetch("/api/profile", {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": token
    },
    body: JSON.stringify(data)
  });

  const result = await response.json().catch(() => null);

  if (!response.ok) {
    throw new Error(result?.error || "Posodobitev profila ni uspela.");
  }

  return result;
}
async function getStudentLeaderboard(period = "week") {
  const response = await fetch(
    `/api/leaderboards/students?period=${encodeURIComponent(period)}`
  );

  const result = await response.json();

  if (!response.ok) {
    throw new Error(result.error || "Pridobivanje lestvice študentov ni uspelo.");
  }

  return result;
}

async function getFacultyLeaderboard() {
  const response = await fetch("/api/leaderboards/faculties");
  const result = await response.json();

  if (!response.ok) {
    throw new Error(result.error || "Pridobivanje lestvice fakultet ni uspelo.");
  }

  return result;
}
async function getProfileStatistics() {
  const response = await fetch("/api/profile/statistics");
  const result = await response.json();

  if (!response.ok) {
    throw new Error(result.error || "Pridobivanje statistike ni uspelo.");
  }

  return result;
}