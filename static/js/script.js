
document.addEventListener("DOMContentLoaded", function () {

    // =====================================
    // 1. CHATBOT FUNCTIONALITY
    // =====================================

    const chatForm = document.getElementById("chat-form");

    if (chatForm) {

        chatForm.addEventListener("submit", function (event) {

            event.preventDefault();

            const input = document.getElementById("chat-input");
            const messages = document.getElementById("chat-messages");

            if (!input || !messages) return;

            const question = input.value.trim();

            if (!question) return;

            const userMessage = document.createElement("p");
            userMessage.textContent = "You: " + question;
            messages.appendChild(userMessage);

            const botMessage = document.createElement("p");

            botMessage.textContent =
                "SkillBridge AI: Chatbot integration is coming soon.";

            botMessage.className = "bot-message";
            messages.appendChild(botMessage);

            input.value = "";

            messages.scrollTop = messages.scrollHeight;

        });

    }


    // =====================================
    // 2. ACTIVE SIDEBAR MENU
    // =====================================

    const currentPage = window.location.pathname;

    const sidebarLinks = document.querySelectorAll(".sidebar-nav a");

    sidebarLinks.forEach(function (link) {

        const linkPath = new URL(link.href).pathname;

        if (linkPath === currentPage) {
            link.classList.add("active");
        }

    });


    // =====================================
    // 3. SIDEBAR NAVIGATION
    // =====================================

    sidebarLinks.forEach(function (link) {

        link.addEventListener("click", function () {

            sidebarLinks.forEach(function (item) {
                item.classList.remove("active");
            });

            this.classList.add("active");

        });

    });


    // =====================================
    // 4. LOGOUT CONFIRMATION
    // =====================================

    const logoutLink = document.querySelector(".logout-link");

    if (logoutLink) {

        logoutLink.addEventListener("click", function (event) {

            const confirmLogout = confirm(
                "Are you sure you want to logout from SkillBridge AI?"
            );

            if (!confirmLogout) {
                event.preventDefault();
            }

        });

    }


    // =====================================
    // 5. CAREER SEARCH FILTER
    // =====================================

    const careerSearch = document.getElementById("careerSearch");
    const careerChoice = document.getElementById("careerChoice");

    if (careerSearch && careerChoice) {

        careerSearch.addEventListener("input", function () {

            const searchText = this.value.toLowerCase().trim();

            careerChoice.querySelectorAll("optgroup").forEach(function (group) {

                let visibleCount = 0;

                group.querySelectorAll("option").forEach(function (option) {

                    const matches = option.textContent
                        .toLowerCase()
                        .includes(searchText);

                    option.hidden = !matches;

                    if (matches) {
                        visibleCount++;
                    }

                });

                group.hidden = visibleCount === 0;

            });

            // Filter options outside optgroups
            careerChoice.querySelectorAll(":scope > option").forEach(
                function (option, index) {

                    if (index === 0) return;

                    option.hidden = !option.textContent
                        .toLowerCase()
                        .includes(searchText);

                }
            );

        });

    }


    // =====================================
    // 6. ROADMAP PROGRESS
    // =====================================

    const stageCheckboxes =
        document.querySelectorAll(".stage-checkbox");

    const progressFill =
        document.getElementById("progressFill");

    const progressPercent =
        document.getElementById("progressPercent");

    const progressText =
        document.getElementById("progressText");

    function updateRoadmapProgress() {

        const total = stageCheckboxes.length;

        if (total === 0 || !progressFill) return;

        const completed = document.querySelectorAll(
            ".stage-checkbox:checked"
        ).length;

        const percentage = Math.round(
            (completed / total) * 100
        );

        progressFill.style.width = percentage + "%";

        if (progressPercent) {
            progressPercent.textContent = percentage + "%";
        }

        if (progressText) {
            progressText.textContent =
                completed + " of " + total + " stages completed";
        }

    }

    stageCheckboxes.forEach(function (checkbox) {

        checkbox.addEventListener("change", updateRoadmapProgress);

    });

    updateRoadmapProgress();


    // =====================================
    // 7. CONSOLE MESSAGE
    // =====================================

    console.log("SkillBridge AI loaded successfully!");

});
