import {fetchData} from "/static/script_sidebar.js";

(async () => {
    const currentStatus = await fetchData(false, false, 'inputTicket');
    console.log('Got status:', currentStatus);
})();

async function fetchTicketData() {
    try {
        const response = await fetch('/ticket'); // Replace with your actual endpoint
        const ticketData = await response.json();
        displayTicketData(ticketData);
    } catch (error) {
        console.error('Error fetching ticket data:', error);
    }
}

function displayTicketData(ticketData) {
    const ticketSummaryContent = document.getElementById('ticket-summary-content');
    ticketSummaryContent.innerHTML = ''; // Clear existing content

    // Create a single ticket element
    const ticketElement = document.createElement('div');
    ticketElement.className = 'flex flex-col gap-2';

    // Iterate over the keys in the ticketData object
    for (const [key, value] of Object.entries(ticketData)) {
        const lineElement = document.createElement('p');
        lineElement.innerHTML = `<span class="font-medium">${key}:</span> ${value}`;
        ticketElement.appendChild(lineElement);
    }

    ticketSummaryContent.appendChild(ticketElement);
}

// Fetch ticket data when the page loads
window.onload = function() {
    fetchTicketData();
};