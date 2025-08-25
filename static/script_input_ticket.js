import {fetchData} from "/static/script_sidebar.js";

(async () => {
    const currentStatus = await fetchData(false, false, 'inputTicket');
    console.log('Got status:', currentStatus);
})();

async function loadInputFields() {
    const response = await fetch('/input-ticket-fields?value=true');
    if (!response.ok) {
        console.error('No data file or failed to fetch input fields');
        return;
    }
    const data = await response.json();
    console.log('Got field type data:', data);

    const container = document.getElementById('inputFieldsContainer');
    container.innerHTML = '';

    // Convert object fields to array if needed
    const fieldsArray = Array.isArray(data.fields) ? data.fields : Object.entries(data.fields || {}).map(([name, type]) => ({
        name, type
    }));

    // Section wrapper with margin and spacing
    const section = document.createElement('section');
    section.className = 'mt-10 text-gray-700 space-y-6';

    fieldsArray.slice(1).forEach(field => {
        // Label
        const label = document.createElement('p');
        label.textContent = `${field.name}:`;
        label.className = 'font-semibold mb-2';

        // Input or select
        let input;
        if (field.type === 'numerical') {
            input = document.createElement('input');
            input.type = 'number';
            input.className = 'border border-gray-300 rounded px-3 py-2 w-full';
        } else if (field.type === 'categorical') {
            input = document.createElement('select');
            input.className = 'border border-gray-300 rounded px-3 py-2 w-full';

            // Add default empty option
            const defaultOption = document.createElement('option');
            defaultOption.value = '';
            defaultOption.textContent = '-- Select --';
            input.appendChild(defaultOption);

            // Add options from categoricalValues
            if (data.categories[field.name]) {
                data.categories[field.name].forEach(optionValue => {
                    const option = document.createElement('option');
                    option.value = optionValue;
                    option.textContent = optionValue;
                    input.appendChild(option);
                });
            }
        } else {
            input = document.createElement('input');
            input.type = 'text';
            input.className = 'border border-gray-300 rounded px-3 py-2 w-full';
        }

        input.name = field.name;

        const div = document.createElement('div');
        div.appendChild(label);
        div.appendChild(input);
        section.appendChild(div);
    });

    container.appendChild(section);

    createSubmitButton(container, fieldsArray);
}

function createSubmitButton(container, fields) {
    const button = document.createElement('button');
    button.textContent = 'Submit';
    button.className = 'mt-6 bg-gray-400 text-white font-bold py-2 px-4 rounded cursor-not-allowed';
    button.disabled = true;

    container.appendChild(button);

    // Enable button only if all fields are filled
    const inputs = container.querySelectorAll('input, select');
    inputs.forEach(input => {
        input.addEventListener('input', () => {
            let allFilled = true;

            inputs.forEach(i => {
                if (!i.value.trim()) {
                    allFilled = false;
                    i.classList.add('border-red-500');
                } else {
                    i.classList.remove('border-red-500');
                }
            });

            if (allFilled) {
                button.disabled = false;
                button.classList.remove('bg-gray-400', 'cursor-not-allowed');
                button.classList.add('bg-blue-600', 'cursor-pointer');
            } else {
                button.disabled = true;
                button.classList.add('bg-gray-400', 'cursor-not-allowed');
                button.classList.remove('bg-blue-600', 'cursor-pointer');
            }
        });
    });

    //submit handler
    button.addEventListener('click', () => {
        const inputs = container.querySelectorAll('input, select');
        const selectedFields = {};

        inputs.forEach(input => {
            selectedFields[input.name] = input.value;
        });
        console.log(selectedFields);

        fetch(`/submit-ticket`, {
            method: 'POST', headers: {
                'Content-Type': 'application/json'
            }, body: JSON.stringify(selectedFields)
        }).then(res => {
            if (res.redirected) {
                window.location.href = res.url;
            } else if (!res.ok) {
                throw new Error("Failed to submit ticket");
            } else {
                return res.json();
            }
        })
            .then(data => {
                console.log('Submitted successfully!');
            })
            .catch(error => {
                console.error("Error fetching data:", error);
            });
    })
}

loadInputFields();