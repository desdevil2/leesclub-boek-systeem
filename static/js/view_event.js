// Handles AJAX submission to keep the page responsive. Backend should return JSON {registered, spots_left, message} on success.
(function () {
    const form = document.getElementById('register-form');
    if (!form) return;
    form.addEventListener('submit', async function (e) {
        e.preventDefault();
        const msgEl = document.getElementById('message');
        msgEl.textContent = '';
        const data = new FormData(form);
        try {
            const res = await fetch(form.action, {
                method: (form.method || 'POST'),
                body: data,
                headers: { 'X-Requested-With': 'XMLHttpRequest' }
            });
            responseText = await res.text()
            if (responseText == "SUCCES") {
                const json = await res.json().catch(() => ({ success: true, message: 'Registered' }));
                msgEl.classList.remove('error');
                msgEl.textContent = json.message || 'Registered successfully';
                if (json.registered != null) {
                    document.getElementById('registered-count').textContent = json.registered;
                }
                if (json.spots_left != null) {
                    document.getElementById('spots-left').textContent = json.spots_left;
                }
                updateRegistered()
            }
            else if (responseText == "FULL") {
                msgEl.classList.add('error');
                msgEl.textContent = "Registration failed, event is full!"
            }
            else if (responseText == "DUPLICATE") {
                msgEl.classList.add('error');
                msgEl.textContent = "You are already registered!"
            }
            else {
                msgEl.classList.add('error');
                msgEl.textContent = "Error while trying to register!";
            }

            form.reset();
        } catch (err) {
            msgEl.classList.add('error');
            msgEl.textContent = 'Network error, try again.';
            console.log(err)
        }
    });
})();


document.addEventListener("DOMContentLoaded", () => {

    const eventItems = document.querySelectorAll(".event-item");

    const bookImage = document.getElementById("book-image");
    const bookTitle = document.getElementById("book-title");
    const bookDescription = document.getElementById("book-description");

    const registeredCount = document.getElementById("registered-count");
    const spotsLeft = document.getElementById("spots-left");

    const eventDate = document.getElementById("event-date");
    const eventTime = document.getElementById("event-time");
    const eventLocation = document.getElementById("event-location");


    eventItems.forEach(item => {

        item.addEventListener("click", () => {

            // Remove active styling from previous selection
            eventItems.forEach(event => {
                event.classList.remove("active");
            });

            // Highlight selected event
            item.classList.add("active");

            // Read event information
            const data = item.dataset;

            // Update book information
            bookTitle.textContent = data.title;
            bookDescription.textContent = data.description;

            bookImage.src = data.image;
            bookImage.alt = data.title;

            // Update registration statistics
            const registered = Number(data.registered) || 0;

            registeredCount.textContent = registered;

            if (data.capacity !== "") {
                spotsLeft.textContent =
                    Number(data.capacity) - registered;
            } else {
                spotsLeft.textContent = "—";
            }

            // Update event information
            eventDate.textContent = data.date;
            eventTime.textContent = data.time;
            eventLocation.textContent = data.location;
            reloadVisitors(data.id);
            activateUnregisterButtons();
        });

    });

    activateUnregisterButtons();

}
);

function updateRegistered() {
    registered = document.getElementById("registered-count")
    registered.innerHTML = parseInt(registered.innerHTML) + 1
    spotsLeft = document.getElementById("spots-left")
    spotsLeft.innerHTML = parseInt(spotsLeft.innerHTML) - 1

    eventId = document.getElementById("event-id").value;
    const eventItems = document.querySelectorAll(".event-item");
    eventItems.forEach(element => {
        if (element.dataset.id == eventId) {
            element.dataset.registered = String(Number(element.dataset.registered) + 1);
        }
    });
}

const deleteButton = document.getElementById("delete-event-btn");

deleteButton.addEventListener("click", async function () {
    const activeEvent = document.querySelector(".event-item.active");

    if (!activeEvent) {
        alert("No event selected.");
        return;
    }

    const eventId = activeEvent.dataset.id;

    if (!confirm("Are you sure you want to delete this event?")) {
        return;
    }
    const response = await fetch("/delete_event", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            id: eventId
        })
    });

    const responseText = await response.text();
    if (responseText == "SUCCES") {
        // Remove deleted event from the sidebar
        activeEvent.remove();

        // Select the next available event
        const remainingEvents = document.querySelectorAll(
            "#event-list .event-item[data-id]"
        );

        if (remainingEvents.length > 0) {
            remainingEvents[0].click();
        } else {
            location.reload();
        }

    }
    else {
        console.log("Error deleting event:")
        console.log(responseText);
    }


});


function reloadVisitors(id) {
    const eventList = document.getElementById("visitor-list")
    eventList.innerHTML = "";
    var allEvents = "";
    var registeredList = visitors[id];
    console.log(visitors);
    console.log(id);
    console.log(visitors[id]);
    registeredList.forEach((registered) => {
        var html = '<div class="participant"> <span class="event-name">';
        html += registered.name;
        html += '</span> <span class="event-date">';
        html += registered.email;
        html += '</span> <button class="unregister-participant-btn" data-email="' + registered.email + '" data-name="' + registered.name + '"> Unregister participant</button></div>';
        allEvents += html;
    });
    eventList.innerHTML = allEvents;

}


function activateUnregisterButtons () {
    const unregisterButtons = document.querySelectorAll(".unregister-participant-btn")
    unregisterButtons.forEach(item => {
        item.addEventListener("click", async (e) => {
            if (!confirm("Are you sure you want to delete this event?")) {
                return;
            }
            const activeEvent = document.querySelector(".event-item.active");

            const eventId = activeEvent.dataset.id;
            const response = await fetch("/unregister_participant", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    email: item.dataset.email,
                    id: eventId
                })
            });

            const responseText = await response.text();
            if (responseText == "SUCCES") {
                // Remove unregistered person
                item.parentNode.remove();
                alert("Succes!");
            }
            else {
                alert(responseText);
            }
        }
        );
    });
}
