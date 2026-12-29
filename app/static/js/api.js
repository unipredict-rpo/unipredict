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