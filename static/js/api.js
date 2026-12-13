function getCookie(name) {
  const m = document.cookie.match("(^|;)\\s*" + name + "\\s*=\\s*([^;]+)");
  return m ? decodeURIComponent(m.pop()) : null;
}

async function apiRequest(url, method = "GET", body = null) {
  const options = { method, headers: { "Accept": "application/json" }, credentials: "same-origin" };
  if (method !== "GET") {
    options.headers["Content-Type"] = "application/json";
    options.headers["X-CSRFToken"] = getCookie("csrftoken");
  }
  if (body) options.body = JSON.stringify(body);
  const response = await fetch(url, options);
  if (response.status === 204) return null;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const err = new Error(data.detail || "Błąd " + response.status);
    err.status = response.status;
    err.data = data;
    throw err;
  }
  return data;
}

const apiGet = (url) => apiRequest(url);
const apiPost = (url, body) => apiRequest(url, "POST", body);
const apiPut = (url, body) => apiRequest(url, "PUT", body);
const apiDelete = (url) => apiRequest(url, "DELETE");

function showAlert(message, type = "info") {
  const box = document.getElementById("alerts");
  const div = document.createElement("div");
  div.className = `alert alert-${type} alert-dismissible fade show`;
  div.innerHTML = `${message}<button type="button" class="btn-close" data-bs-dismiss="alert"></button>`;
  box.appendChild(div);
}
