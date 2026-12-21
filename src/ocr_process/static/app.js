const STATUS_LABELS = {
  received: "مستلمة",
};

const form = document.getElementById("upload-form");
const fileInput = document.getElementById("invoice-file");
const fileName = document.getElementById("file-name");
const statusEl = document.getElementById("upload-status");
const listStatus = document.getElementById("list-status");
const emptyState = document.getElementById("empty-state");
const tableWrap = document.querySelector(".table-wrap");
const rows = document.getElementById("invoice-rows");
const submitButton = form.querySelector("button[type=submit]");

function formatUploadTime(value) {
  return new Intl.DateTimeFormat("ar", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

function showListError() {
  emptyState.hidden = true;
  tableWrap.hidden = true;
  listStatus.hidden = false;
  listStatus.textContent = "تعذر تحميل قائمة الفواتير.";
}

function renderInvoices(invoices) {
  rows.replaceChildren();
  const hasInvoices = invoices.length > 0;
  listStatus.hidden = true;
  emptyState.hidden = hasInvoices;
  tableWrap.hidden = !hasInvoices;

  for (const invoice of invoices) {
    const row = document.createElement("tr");
    const filename = document.createElement("td");
    const status = document.createElement("td");
    const uploadedAt = document.createElement("td");
    const link = document.createElement("a");
    link.href = `/invoices/${invoice.id}`;
    link.textContent = invoice.filename;
    filename.append(link);
    status.textContent = STATUS_LABELS[invoice.status] ?? invoice.status;
    uploadedAt.textContent = formatUploadTime(invoice.uploaded_at);
    row.append(filename, status, uploadedAt);
    rows.append(row);
  }
}

async function loadInvoices() {
  try {
    const response = await fetch("/api/invoices");
    if (!response.ok) {
      showListError();
      return;
    }
    const payload = await response.json();
    renderInvoices(payload.invoices);
  } catch {
    showListError();
  }
}

fileInput.addEventListener("change", () => {
  fileName.textContent = fileInput.files[0]?.name ?? "لم يتم اختيار ملف";
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const file = fileInput.files[0];
  if (!file) {
    return;
  }

  const body = new FormData();
  body.append("file", file);
  statusEl.hidden = false;
  statusEl.textContent = "جارٍ رفع الفاتورة...";
  submitButton.disabled = true;

  try {
    const response = await fetch("/api/invoices", {
      method: "POST",
      body,
    });

    if (!response.ok) {
      statusEl.textContent = "تعذر رفع الفاتورة.";
      return;
    }

    form.reset();
    fileName.textContent = "لم يتم اختيار ملف";
    statusEl.textContent = "تم رفع الفاتورة.";
    await loadInvoices();
  } catch {
    statusEl.textContent = "تعذر رفع الفاتورة.";
  } finally {
    submitButton.disabled = false;
  }
});

loadInvoices();
