import {fetchData} from "/static/script_sidebar.js";

(async () => {
  const currentStatus = await fetchData(false, true, 'inputReleases');
  console.log('Got status:', currentStatus);
  document.getElementById('uploaded-file-name_Release').textContent = currentStatus.releases;
  if (currentStatus.releases) {
        fetch(`/preview-csv?filename=${encodeURIComponent(currentStatus.releases)}`).then(res => {
            if (!res.ok) throw new Error("Failed to fetch CSV preview");
            return res.json();
        }).then((csvPreview) => {
                console.log("CSV Preview:", csvPreview);
                displayCSVData(csvPreview.header, csvPreview.first_row);
            })
            .catch(error => {
                console.error("Error fetching data:", error);
                // Optional: show an error message to the user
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

    fetch('/input-releases', {
        method: 'POST',
        body: formData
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
            fetchData(false, true, 'inputReleases').then(currentStatus => {
  console.log('Got status:', currentStatus);});
            // Display the CSV data in a table
            displayCSVData(data.header, data.first_row);
        })
        .catch(error => {
            responseDiv.innerHTML = `<p style="color: red;">Error: ${error.message}</p>`;
            console.error('There was a problem with the fetch operation:', error);
        });
}

function displayCSVData(header, dataRows) {
    const jsonResponseDiv = document.getElementById('jsonResponse');
    const jsonResponseLine = document.getElementById('jsonResponse_line');
    const jsonResponseTitle = document.getElementById('jsonResponse_header');
    const jsonResponseText = document.getElementById('jsonResponse_text');
    jsonResponseDiv.classList.remove('hidden');
    jsonResponseLine.classList.remove('hidden');
    jsonResponseTitle.classList.remove('hidden');
    jsonResponseText.classList.remove('hidden');

    // Create a table element
    const table = document.createElement('table');
    table.classList.add('min-w-full', 'border', 'border-gray-300', 'mt-4', 'ml-0');

    // Create table header
    const thead = document.createElement('thead');
    const headerRow = document.createElement('tr');
    header.forEach(col => {
        const th = document.createElement('th');
        th.classList.add('border', 'border-gray-300', 'p-2', 'bg-gray-300', 'text-left', 'text-gray-700');
        th.textContent = col;
        headerRow.appendChild(th);
    });
    thead.appendChild(headerRow);
    table.appendChild(thead);

    // Create table body
    const tbody = document.createElement('tbody');

    // Check if dataRows is defined and is an array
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

    table.appendChild(tbody);

    // Clear previous content and append the new table
    jsonResponseDiv.innerHTML = '';
    jsonResponseDiv.appendChild(table);

    // Create arrow link
    const arrowLink = document.createElement('a');
    arrowLink.href = '/input-ticket';
    arrowLink.classList.add(
        'inline-flex', 'items-center', 'mt-6', 'text-blue-600',
        'hover:text-blue-800', 'font-semibold', 'cursor-pointer'
    );
    arrowLink.innerHTML = `
        Continue
        <svg xmlns="http://www.w3.org/2000/svg" 
             class="h-5 w-5 ml-2" fill="none" viewBox="0 0 24 24" 
             stroke="currentColor" stroke-width="2" stroke-linecap="round" 
             stroke-linejoin="round">
          <path d="M9 5l7 7-7 7" />
        </svg>
    `;

    jsonResponseDiv.appendChild(arrowLink);
}




