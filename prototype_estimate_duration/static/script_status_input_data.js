import {fetchData} from "/static/script_sidebar.js";

(async () => {
    const currentStatus = await fetchData(true, false, 'inputModel');
    console.log('Got status:', currentStatus);
    document.getElementById('uploaded-file-name').textContent = currentStatus.data;
    if (currentStatus.data) {
        // Fetch CSV preview
        fetch(`/preview-csv?filename=${encodeURIComponent(currentStatus.data)}`)
            .then(res => {
                if (!res.ok) throw new Error("Failed to fetch CSV preview");
                return res.json();
            })
            .then(csvPreview => {
                console.log("CSV Preview:", csvPreview);
                // Fetch field types
                fetch(`/input-ticket-fields`)
                    .then(res => {
                        if (!res.ok) throw new Error("Failed to fetch field types");
                        return res.json();
                    })
                    .then(fieldTypeResponse => {
                        const fieldTypes = fieldTypeResponse.fields || {};
                        console.log("Field Types:", fieldTypes);
                        displayCSVData(csvPreview.header, csvPreview.first_row, fieldTypes);
                    })
                    .catch(err => {
                        console.error("Error fetching field types:", err);
                        displayCSVData(csvPreview.header, csvPreview.first_row, {});
                    });
            })
            .catch(error => {
                console.error("Error fetching CSV preview:", error);
            });
    }
})();



document.getElementById('upload-form').onsubmit = function (e) {
    e.preventDefault();
    uploadFile();
};

function uploadFile() {
    console.log("upload File called")
    const form = document.getElementById('upload-form');
    const formData = new FormData(form);
    const responseDiv = document.getElementById('response');
    const jsonResponseDiv = document.getElementById('jsonResponse');

    fetch('/ml-data', {
        method: 'POST', body: formData
    })
        .then(response => {
            if (!response.ok) {
                throw new Error('Network response was not ok');
            }
            return response.json();
        })
        .then(data => {
            // Handle the successful response
            console.log("Upload successful:", data);
            document.getElementById('uploaded-file-name_table').textContent = data.filename;
            fetchData(true, false, 'inputModel').then(currentStatus => {
                console.log('Got status:', currentStatus);
            });
            // Display the CSV data in a table
            displayCSVData(data.header, data.first_row);
        })
        .catch(error => {
            responseDiv.innerHTML = `<p style="color: red;">Error: ${error.message}</p>`;
            console.error('There was a problem with the fetch operation:', error);
        });
}

function displayCSVData(header, dataRows, existingTypes = {}) {
    showContainers();
    const table = createTable(header, dataRows);
    updateJsonResponseDiv(table);
    createSubmitSection(table, header, existingTypes);
}

function showContainers() {
    const ids = ['jsonResponse', 'jsonResponse_line', 'jsonResponse_header', 'jsonResponse_text'];
    ids.forEach(id => {
        const el = document.getElementById(id);
        if (el) el.classList.remove('hidden');
    });
}

function createTable(header, dataRows) {
    const table = document.createElement('table');
    table.classList.add('min-w-full', 'border', 'border-gray-300', 'mt-4', 'ml-0');

    const thead = document.createElement('thead');
    thead.appendChild(createHeaderRow(header));
    thead.appendChild(createTypeRow(header));
    table.appendChild(thead);

    table.appendChild(createTableBody(dataRows));

    return table;
}

function createHeaderRow(header) {
    const headerRow = document.createElement('tr');
    header.forEach(col => {
        const th = document.createElement('th');
        th.classList.add('border', 'border-gray-300', 'p-2', 'bg-gray-300', 'text-left', 'text-gray-700');
        th.textContent = col;
        headerRow.appendChild(th);
    });
    return headerRow;
}

function createTypeRow(header) {
    const typeRow = document.createElement('tr');
    header.forEach((col, idx) => {
        const typeTh = document.createElement('th');
        typeTh.classList.add('border', 'border-gray-300', 'p-2', 'text-left', 'text-gray-500', 'text-sm');

        if (idx === 0) {
            typeTh.textContent = "Numerical (fixed)";
        } else {
            const select = document.createElement('select');
            select.classList.add('p-1', 'border', 'rounded', 'text-gray-500', 'text-sm');
            select.setAttribute('data-column', col);
            ["Numerical", "Categorical", "Multilabel Categorical"].forEach(type => {
                const option = document.createElement('option');
                option.value = type.toLowerCase();
                option.textContent = type;
                select.appendChild(option);
            });
            typeTh.appendChild(select);
        }

        typeRow.appendChild(typeTh);
    });
    return typeRow;
}

function createTableBody(dataRows) {
    const tbody = document.createElement('tbody');
    if (Array.isArray(dataRows)) {
        dataRows.forEach(row => {
            const tr = document.createElement('tr');
            row.forEach(cell => {
                const td = document.createElement('td');
                td.classList.add('border', 'border-gray-300', 'p-2', 'text-gray-700');
                td.textContent = cell;
                tr.appendChild(td);
            });
            tbody.appendChild(tr);
        });
    }
    return tbody;
}

function updateJsonResponseDiv(table) {
    const jsonResponseDiv = document.getElementById('jsonResponse');
    jsonResponseDiv.innerHTML = '';
    jsonResponseDiv.appendChild(table);
}

function createSubmitSection(table, header, existingTypes = {}) {
    const jsonResponseText = document.getElementById('jsonResponse_buttons');

    const submitBtn = document.createElement('button');
    submitBtn.textContent = "Submit Field Types";
    submitBtn.classList.add('mt-6', 'px-4', 'py-2', 'bg-blue-600', 'text-white', 'rounded', 'hover:bg-blue-700');

    const buttonContainer = document.createElement('div');
    buttonContainer.classList.add('flex', 'items-center', 'gap-4', 'mt-4');
    buttonContainer.appendChild(submitBtn);
    jsonResponseText.innerHTML = '';
    jsonResponseText.appendChild(buttonContainer);

    const selects = table.querySelectorAll('select');
    let allMatched = true;

    selects.forEach(select => {
        const colName = select.getAttribute('data-column');
        const savedType = existingTypes[colName];
        if (savedType) {
            select.value = savedType;
        } else {
            allMatched = false;
        }
    });

    if (allMatched) {
        // Show green submitted button + continue link immediately
        showSubmittedSection(buttonContainer);
        return;
    }

    // Attach submit handler
    submitBtn.onclick = () => {
        const selections = {};
        selections[header[0]] = "numerical";

        selects.forEach(select => {
            const colName = select.getAttribute('data-column');
            selections[colName] = select.value;
        });

        console.log("Selected field types", selections)
        document.getElementById('loading-screen').classList.remove('hidden');

        fetch('/input-field-types', {
            method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(selections)
        })
            .then(res => {
                document.getElementById('loading-screen').classList.add('hidden');
                if (!res.ok) throw new Error("Failed to submit field types");
                return res.json();
            })
            .then(data => {
                console.log("Field types submitted successfully!", data);
                // Show green submitted button + continue link
                showSubmittedSection(buttonContainer);
            })
            .catch(err => {
                document.getElementById('loading-screen').classList.add('hidden');
                console.error("Submission error:", err);
                const messageDiv = document.createElement('div');
                messageDiv.textContent = "There was a problem submitting your field types.";
                messageDiv.classList.add('text-red-600', 'mt-2');
                buttonContainer.appendChild(messageDiv);
            });
    };
}

function showSubmittedSection(buttonContainer) {
    buttonContainer.innerHTML = '';

    const submittedBtn = document.createElement('button');
    submittedBtn.textContent = "Submitted!";
    submittedBtn.classList.add('mt-6', 'px-4', 'py-2', 'bg-green-600', 'text-white', 'rounded');

    const continueLink = document.createElement('a');
    continueLink.id = 'continue-link';
    continueLink.href = '/input-releases';
    continueLink.classList.add('inline-flex', 'items-center', 'text-blue-600', 'hover:text-blue-800', 'font-semibold', 'cursor-pointer', 'mt-6', 'ml-4');
    continueLink.innerHTML = `
        Continue
        <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5 ml-2" fill="none"
             viewBox="0 0 24 24" stroke="currentColor" stroke-width="2"
             stroke-linecap="round" stroke-linejoin="round">
          <path d="M9 5l7 7-7 7" />
        </svg>`;

    buttonContainer.appendChild(submittedBtn);
    buttonContainer.appendChild(continueLink);
}

// document.addEventListener('DOMContentLoaded', () => {
//     console.log('Ready for displaying Data!');
//     displayCSVData(["Col1", "Col2", "Col3"], [["1", "a", "x"], ["2", "b", "y"],]);
// });
