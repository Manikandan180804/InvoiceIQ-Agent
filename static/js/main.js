// Document Data Extractor Interactive Frontend JavaScript
document.addEventListener("DOMContentLoaded", () => {
    const dropZone = document.getElementById("drop-zone");
    const fileInput = document.getElementById("file-input");
    const btnProcess = document.getElementById("btn-process");
    const typeHint = document.getElementById("type-hint");
    const samplesList = document.getElementById("samples-list");
    
    const emptyState = document.getElementById("empty-state");
    const loaderState = document.getElementById("loader-state");
    const resultsState = document.getElementById("results-state");

    const tabBtns = document.querySelectorAll(".tab-btn");
    const tabContents = document.querySelectorAll(".tab-content");

    let selectedFile = null;
    let currentExtractionData = null;

    // Load available sample documents
    loadSamplesList();

    // Drag and Drop Events
    if (dropZone && fileInput) {
        dropZone.addEventListener("click", () => fileInput.click());

        dropZone.addEventListener("dragover", (e) => {
            e.preventDefault();
            dropZone.classList.add("drag-over");
        });

        dropZone.addEventListener("dragleave", () => {
            dropZone.classList.remove("drag-over");
        });

        dropZone.addEventListener("drop", (e) => {
            e.preventDefault();
            dropZone.classList.remove("drag-over");
            if (e.dataTransfer.files.length > 0) {
                handleFileSelected(e.dataTransfer.files[0]);
            }
        });

        fileInput.addEventListener("change", (e) => {
            if (e.target.files.length > 0) {
                handleFileSelected(e.target.files[0]);
            }
        });
    }

    function handleFileSelected(file) {
        selectedFile = file;
        const dropText = dropZone.querySelector(".drop-text");
        if (dropText) {
            dropText.innerHTML = `Selected File: <span class="highlight">${file.name}</span> (${(file.size / 1024).toFixed(1)} KB)`;
        }
        if (btnProcess) {
            btnProcess.disabled = false;
        }
    }

    // Process File Click
    if (btnProcess) {
        btnProcess.addEventListener("click", () => {
            if (!selectedFile) return;
            uploadAndExtract(selectedFile);
        });
    }

    function uploadAndExtract(file) {
        showLoader();
        const formData = new FormData();
        formData.append("file", file);
        if (typeHint && typeHint.value) {
            formData.append("document_type_hint", typeHint.value);
        }

        fetch("/extract", {
            method: "POST",
            body: formData
        })
        .then(res => res.json())
        .then(data => {
            currentExtractionData = data;
            renderResults(data);
        })
        .catch(err => {
            alert("Extraction error: " + err);
            hideLoader();
        });
    }

    // Quick Sample Click Handler
    function loadSamplesList() {
        if (!samplesList) return;
        fetch("/samples")
        .then(res => res.json())
        .then(samples => {
            samplesList.innerHTML = "";
            samples.forEach(s => {
                const item = document.createElement("div");
                item.className = "sample-item";
                item.innerHTML = `<span>📄 ${s.filename}</span> <span class="badge-pass">Sample</span>`;
                item.addEventListener("click", () => {
                    fetchSampleAndProcess(s.filename, s.output_url);
                });
                samplesList.appendChild(item);
            });
        })
        .catch(err => {
            samplesList.innerHTML = "<div class='drop-sub'>Failed to load sample list</div>";
        });
    }

    function fetchSampleAndProcess(filename, outputUrl) {
        showLoader();
        if (outputUrl) {
            fetch(outputUrl)
            .then(res => res.json())
            .then(data => {
                currentExtractionData = data;
                renderResults(data);
            })
            .catch(() => {
                fetchSampleFileDirectly(filename);
            });
        } else {
            fetchSampleFileDirectly(filename);
        }
    }

    function fetchSampleFileDirectly(filename) {
        fetch(`/samples/${filename}`)
        .then(res => res.blob())
        .then(blob => {
            const file = new File([blob], filename);
            uploadAndExtract(file);
        });
    }

    // Tab Navigation
    tabBtns.forEach(btn => {
        btn.addEventListener("click", () => {
            tabBtns.forEach(b => b.classList.remove("active"));
            tabContents.forEach(c => c.classList.remove("active"));

            btn.classList.add("active");
            const target = btn.getAttribute("data-tab");
            const targetElem = document.getElementById(target);
            if (targetElem) {
                targetElem.classList.add("active");
            }
        });
    });

    // Render Results Safely
    function renderResults(data) {
        hideLoader();
        if (emptyState) emptyState.classList.add("hidden");
        if (resultsState) resultsState.classList.remove("hidden");

        // Status & Confidence
        const statusTag = document.getElementById("status-tag");
        if (statusTag) {
            statusTag.textContent = (data.extraction_status || "OK").toUpperCase();
            statusTag.className = `status-tag ${data.extraction_status || "ok"}`;
        }

        const conf = data.overall_confidence || 0.0;
        const confVal = document.getElementById("conf-val");
        if (confVal) confVal.textContent = conf.toFixed(2);

        const confBar = document.getElementById("conf-bar");
        if (confBar) confBar.style.width = `${(conf * 100).toFixed(0)}%`;

        const docTypeTag = document.getElementById("doc-type-tag");
        if (docTypeTag) docTypeTag.textContent = (data.document_type || "document").replace("_", " ");

        // Render Validation Audit
        const valList = document.getElementById("validation-list");
        if (valList) {
            valList.innerHTML = "";
            (data.validation || []).forEach(v => {
                const item = document.createElement("div");
                item.className = "val-item";
                const badgeClass = v.result === "pass" ? "badge-pass" : (v.result === "fail" ? "badge-fail" : "badge-na");
                item.innerHTML = `
                    <div class="val-left">
                        <span class="val-name">${formatCheckName(v.check)}</span>
                        <span class="val-msg">${v.message}</span>
                    </div>
                    <span class="${badgeClass}">${v.result.toUpperCase()}</span>
                `;
                valList.appendChild(item);
            });
        }

        // Render Structured Form
        const header = data.header || {};
        setElementText("v-doc-num", header.document_number || "N/A");
        setElementText("v-issue-date", header.issue_date || "N/A");
        setElementText("v-due-date", header.due_date || "N/A");
        setElementText("v-currency", header.currency || "N/A");
        setElementText("v-vendor", (header.vendor && header.vendor.name) || "N/A");
        setElementText("v-buyer", (header.buyer && header.buyer.name) || "N/A");

        const summary = data.summary || {};
        setElementText("v-subtotal", formatMoney(summary.subtotal, header.currency));
        setElementText("v-tax", formatMoney(summary.tax, header.currency));
        setElementText("v-discount", formatMoney(summary.discount, header.currency));
        setElementText("v-shipping", formatMoney(summary.shipping, header.currency));
        setElementText("v-grand-total", formatMoney(summary.grand_total, header.currency));

        const tbody = document.getElementById("v-line-items-body");
        if (tbody) {
            tbody.innerHTML = "";
            (data.line_items || []).forEach(li => {
                const tr = document.createElement("tr");
                tr.innerHTML = `
                    <td>${li.description}</td>
                    <td>${li.quantity !== null ? li.quantity : "-"}</td>
                    <td>${formatMoney(li.unit_price, header.currency)}</td>
                    <td>${formatMoney(li.line_total, header.currency)}</td>
                `;
                tbody.appendChild(tr);
            });
            if ((data.line_items || []).length === 0) {
                tbody.innerHTML = "<tr><td colspan='4' style='text-align:center; color: var(--text-muted);'>No line items extracted</td></tr>";
            }
        }

        // Render JSON Output
        const jsonViewer = document.getElementById("json-viewer");
        if (jsonViewer) {
            const codeElem = jsonViewer.querySelector("code");
            if (codeElem) {
                codeElem.textContent = JSON.stringify(data, null, 2);
            }
        }
    }

    function setElementText(id, text) {
        const elem = document.getElementById(id);
        if (elem) elem.textContent = text;
    }

    function formatCheckName(checkStr) {
        return checkStr.replace(/_/g, " ").replace(/\b\w/g, c => c.toUpperCase());
    }

    function formatMoney(val, currency) {
        if (val === null || val === undefined) return "N/A";
        const symbol = currency === "EUR" ? "€" : (currency === "GBP" ? "£" : (currency === "INR" ? "₹" : "$"));
        return `${symbol}${val.toFixed(2)}`;
    }

    function showLoader() {
        if (emptyState) emptyState.classList.add("hidden");
        if (resultsState) resultsState.classList.add("hidden");
        if (loaderState) loaderState.classList.remove("hidden");
    }

    function hideLoader() {
        if (loaderState) loaderState.classList.add("hidden");
    }

    // Copy JSON Button
    const btnCopy = document.getElementById("btn-copy-json");
    if (btnCopy) {
        btnCopy.addEventListener("click", () => {
            if (!currentExtractionData) return;
            navigator.clipboard.writeText(JSON.stringify(currentExtractionData, null, 2));
            const originalText = btnCopy.textContent;
            btnCopy.textContent = "Copied! ✓";
            btnCopy.style.borderColor = "var(--pass-green)";
            btnCopy.style.color = "var(--pass-green)";
            setTimeout(() => {
                btnCopy.textContent = originalText;
                btnCopy.style.borderColor = "";
                btnCopy.style.color = "";
            }, 2000);
        });
    }
});
