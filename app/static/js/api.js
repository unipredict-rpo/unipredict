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