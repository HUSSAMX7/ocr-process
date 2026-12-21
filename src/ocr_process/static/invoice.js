const STATUS_LABELS = {
  received: "مستلمة",
};

const notFound = document.getElementById("not-found");
const invoiceView = document.getElementById("invoice-view");
const statusMessage = document.getElementById("invoice-status-message");
const imageEl = document.getElementById("invoice-image");
const pdfEl = document.getElementById("invoice-pdf");
const openPdf = document.getElementById("open-pdf");
const downloadFile = document.getElementById("download-file");

function formatUploadTime(value) {
  return new Intl.DateTimeFormat("ar", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

function formatSize(bytes) {
  return `${bytes} بايت`;
}

function invoiceIdFromPath() {
  const parts = window.location.pathname.split("/").filter(Boolean);
  return parts[0] === "invoices" ? parts[1] : "";
}

function showNotFound() {
  invoiceView.hidden = true;
  statusMessage.hidden = true;
  notFound.hidden = false;
}

function showLoadError() {
  invoiceView.hidden = true;
  notFound.hidden = true;
  statusMessage.hidden = false;
  statusMessage.textContent = "تعذر تحميل الفاتورة.";
}

function showInvoice(invoice) {
  const fileUrl = `/api/invoices/${invoice.id}/file`;
  document.getElementById("invoice-id").textContent = invoice.id;
  document.getElementById("invoice-filename").textContent = invoice.filename;
  document.getElementById("invoice-content-type").textContent = invoice.content_type;
  document.getElementById("invoice-size").textContent = formatSize(invoice.size);
  document.getElementById("invoice-status").textContent =
    STATUS_LABELS[invoice.status] ?? invoice.status;
  document.getElementById("invoice-uploaded-at").textContent = formatUploadTime(
    invoice.uploaded_at,
  );

  downloadFile.href = `${fileUrl}?download=1`;
  downloadFile.setAttribute("download", invoice.filename);

  const isImage =
    invoice.content_type === "image/jpeg" ||
    invoice.content_type === "image/jpg" ||
    invoice.content_type === "image/png";
  const isPdf = invoice.content_type === "application/pdf";

  imageEl.hidden = !isImage;
  pdfEl.hidden = !isPdf;
  openPdf.hidden = !isPdf;

  if (isImage) {
    imageEl.src = fileUrl;
  }
  if (isPdf) {
    pdfEl.src = fileUrl;
    openPdf.href = fileUrl;
  }

  notFound.hidden = true;
  statusMessage.hidden = true;
  invoiceView.hidden = false;
}

async function loadInvoice() {
  const invoiceId = invoiceIdFromPath();
  if (!invoiceId) {
    showNotFound();
    return;
  }

  try {
    const response = await fetch(`/api/invoices/${invoiceId}`);
    if (response.status === 404) {
      showNotFound();
      return;
    }
    if (!response.ok) {
      showLoadError();
      return;
    }
    showInvoice(await response.json());
  } catch {
    showLoadError();
  }
}

loadInvoice();
