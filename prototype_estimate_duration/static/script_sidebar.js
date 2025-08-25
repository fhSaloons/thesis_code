//GET status
//
export async function fetchData(page1, page2, activeStep) {
    try {
        const response = await fetch('/status');
        if (!response.ok) {
            throw new Error('Network response was not ok');
        }
        const data = await response.json();

        const statusDiv = document.getElementById('status');
        statusDiv.setAttribute('data-status', JSON.stringify(data));
        console.log("Updated status", statusDiv);

        updateVisualStatus(data, page1, page2, activeStep);
        console.log("Current Status:", data);

        return data;  // This is the current status returned as resolved Promise
    } catch (error) {
        console.error('There was a problem with the fetch operation:', error);
        return null;
    }
}

function updateVisualStatus(status, page1, page2, activeStep) {


    if (status.ticket != null) {
        //sidebar: green
        setStepStatus('inputTicket', 'done', activeStep)
    }
    if (status.releases != null) {
        //sidebar: green
        setStepStatus('inputReleases', 'done', activeStep)
        if (page2) {
            updateStatus(2)
            document.getElementById('no-data').style.display = 'none';
        }
    } else {
        if (!page2) {
            updateStatus(1)
            document.getElementById('data').style.display = 'none';
        }
    }
    //no data upload
    if (status.data == null && status.model == null) {
        console.log("No data available.");
        // sidebar: blue if current screen
        // main site: "no data available"
        setStepStatus('inputModel', '', activeStep)
        if (page1) {
            updateStatus(1)
            document.getElementById('data').style.display = 'none';
            document.getElementById('model').style.display = 'none';
        }
    } //data uploaded
    else if (status.data !== null && status.model == null) {
        console.log("Data available.");
        // sidebar: orange - Input model
        // main site: "data available"
        setStepStatus('inputModel', 'half', activeStep)
        if (page1) {
            updateStatus(2)
            document.getElementById('no-data').style.display = 'none';
            document.getElementById('model').style.display = 'none';

            console.log("Status.data", status.data)
            document.getElementById('uploaded-file-name').textContent = status.data;
        }
    } //model ready
    else if (status.data !== null && status.model !== null) {
        console.log("Model available.");
        // sidebar: green - Input Model
        // main site: "model available"
        setStepStatus('inputModel', 'done', activeStep)
        if (page1) {
            updateStatus(3)
            document.getElementById('no-data').style.display = 'none';
            document.getElementById('no-model').style.display = 'none';
            console.log("Status.data", status.model)
            document.getElementById('uploaded-model-name').textContent = status.model;
        }
    } //ticket ready
    else if (status.data !== null && status.model !== null && status.ticket === true && status.releases !== null) {
        console.log("Ticket available.");
        // sidebar: green - all & black results
        // main site: "model available"
        setStepStatus('inputModel', 'done', activeStep)
        if (page1) {
            updateStatus(3)
            document.getElementById('no-data').style.display = 'none';
            document.getElementById('no-model').style.display = 'none';
            document.getElementById('uploaded-model-name').textContent = status.model;
            document.getElementById('uploaded-file-name').textContent = status.data;
        }
    }
}

function setStepStatus(stepId, status, activeStep) {
    // Elements
    const circle = document.getElementById(`${stepId}Circle`);
    const text = document.getElementById(`${stepId}Text`);

    // Reset all classes first
    circle.className = 'w-6 h-6 rounded-full border-2 flex items-center justify-center font-bold text-gray-300';
    text.className = 'font-semibold';

    if (status === 'done') {
        circle.classList.add('border-green-600', 'bg-green-600', 'text-white');
        text.classList.add('text-green-600');
    } else if (status === 'half') {
        circle.classList.add('border-orange-600', 'bg-orange-600', 'text-white');
        text.classList.add('text-orange-600');
    } else if (stepId === activeStep) {
        circle.classList.add('border-blue-600', 'bg-blue-600', 'text-white');
        text.classList.add('text-blue-600');
    } else {
        circle.classList.add('border-gray-300', 'text-gray-300', 'bg-white');
        text.classList.add('text-gray-300');
    }
}

function updateStatus(step) {
    const statusDots = document.querySelectorAll('#statusDotsContainer li div');
    console.log("Number of status dots:", statusDots.length);

    if (statusDots.length === 0) {
        console.warn('Element with id someId not found');
    } else {
        // Reset all dots to gray
        statusDots.forEach(dot => {
            dot.classList.remove('bg-blue-600', 'bg-green-500');
            dot.classList.add('bg-gray-300');
        });

        // Update the current step dot
        if (step === 1) { //no data
            console.log("set no-data to blue");
            statusDots[0].classList.remove('bg-gray-300');
            statusDots[0].classList.add('bg-blue-600');
        } else if (step === 2) { //data successful
            console.log("set Data to green");
            statusDots[1].classList.remove('bg-gray-300');
            statusDots[1].classList.add('bg-green-500');
            // statusDots[2].classList.remove('bg-gray-300');
            // statusDots[2].classList.add('bg-green-500');
        } else if (step === 3) { //model successful
            console.log("set Model to green");
            statusDots[1].classList.remove('bg-gray-300');
            statusDots[1].classList.add('bg-green-500');
            statusDots[2].classList.remove('bg-gray-300');
            statusDots[2].classList.add('bg-green-500');
        }
    }
}

//make sidebar clickable
document.getElementById('inputModelStep').addEventListener('click', () => {
    window.location.href = '/';
});

document.getElementById('inputReleaseDateStep').addEventListener('click', () => {
    window.location.href = '/input-releases';
});

document.getElementById('inputTicketStep').addEventListener('click', () => {
    window.location.href = '/input-ticket';
});

document.getElementById('inputResultStep').addEventListener('click', () => {
    window.location.href = '/result';
});