// STEM AI - Application JavaScript

/* ==========================================================
   STEM AI PLATFORM
   APPLICATION JAVASCRIPT
   VERSION 1.0.0
   ========================================================== */

"use strict";

/* ==========================================================
   CONFIGURATION
========================================================== */

const STEM_CONFIG = {
    appName: "STEM AI",
    version: "1.0.0",
    chatEndpoint: "/web/chat",
    maxMessageLength: 10000
};

/* ==========================================================
   ELEMENTS HTML
========================================================== */

const elements = {
    sidebar: document.getElementById("sidebar"),
    overlay: document.getElementById("sidebarOverlay"),
    menuToggle: document.getElementById("menuToggle"),
    closeSidebar: document.getElementById("closeSidebar"),

    newChatBtn: document.getElementById("newChatBtn"),
    upgradeBtn: document.getElementById("upgradeBtn"),

    chatView: document.getElementById("chatView"),
    welcomeScreen: document.getElementById("welcomeScreen"),
    messagesContainer: document.getElementById("messagesContainer"),
    secondaryView: document.getElementById("secondaryView"),

    secondaryTitle: document.getElementById("secondaryTitle"),
    secondaryDescription: document.getElementById("secondaryDescription"),

    chatForm: document.getElementById("chatForm"),
    messageInput: document.getElementById("messageInput"),
    sendBtn: document.getElementById("sendBtn"),

    typingIndicator: document.getElementById("typingIndicator"),

    themeToggle: document.getElementById("themeToggle"),
    voiceBtn: document.getElementById("voiceBtn"),

    connectionStatus: document.getElementById("connectionStatus"),

    userName: document.getElementById("userName"),
    userEmail: document.getElementById("userEmail"),
    userAvatar: document.getElementById("userAvatar")
};

/* ==========================================================
   ETAT DE L'APPLICATION
========================================================== */

const state = {
    loading: false,
    currentView: "chat",
    messages: [],
    conversationId: null,
    recognition: null
};

/* ==========================================================
   INITIALISATION
========================================================== */

document.addEventListener("DOMContentLoaded", () => {

    initializeTheme();
    initializeNavigation();
    initializeChat();
    initializeVoiceRecognition();
    initializeUserProfile();
    initializeKeyboard();

    console.log(
        `${STEM_CONFIG.appName} ${STEM_CONFIG.version} initialisé.`
    );

});

/* ==========================================================
   THEME
========================================================== */

function initializeTheme() {

    const savedTheme = localStorage.getItem("stem_theme");

    if (savedTheme === "light") {
        document.body.classList.add("light-theme");
    }

    elements.themeToggle?.addEventListener("click", toggleTheme);

}

function toggleTheme() {

    document.body.classList.toggle("light-theme");

    const isLight = document.body.classList.contains("light-theme");

    localStorage.setItem(
        "stem_theme",
        isLight ? "light" : "dark"
    );

}

/* ==========================================================
   NAVIGATION
========================================================== */

function initializeNavigation() {

    elements.menuToggle?.addEventListener("click", openSidebar);

    elements.closeSidebar?.addEventListener("click", closeSidebar);

    elements.overlay?.addEventListener("click", closeSidebar);

    document.querySelectorAll(".sidebar-link").forEach(button => {

        button.addEventListener("click", () => {

            const view = button.dataset.view;

            navigateTo(view);

            document.querySelectorAll(".sidebar-link").forEach(link => {
                link.classList.remove("active");
            });

            button.classList.add("active");

            closeSidebar();

        });

    });

    elements.upgradeBtn?.addEventListener("click", () => {
        navigateTo("subscription");
    });

}

function openSidebar() {

    elements.sidebar?.classList.add("open");
    elements.overlay?.classList.add("active");

}

function closeSidebar() {

    elements.sidebar?.classList.remove("open");
    elements.overlay?.classList.remove("active");

}

function navigateTo(view) {

    state.currentView = view;

    const titles = {
        chat: "Assistant IA",
        history: "Historique",
        memory: "Mémoire",
        explore: "Explorer STEM",
        subscription: "Abonnement",
        settings: "Paramètres"
    };

    elements.secondaryView.hidden = true;
    elements.chatView.style.display = "none";

    if (view === "chat") {

        elements.chatView.style.display = "flex";

        return;
    }

    elements.secondaryView.hidden = false;

    elements.secondaryTitle.textContent =
        titles[view] || "STEM AI";

    const descriptions = {
        history: "Retrouvez ici vos conversations précédentes.",
        memory: "Gérez les informations que STEM AI peut mémoriser.",
        explore: "Découvrez les fonctionnalités et possibilités de STEM AI.",
        subscription: "Consultez les formules FREE, PLUS, PREMIUM et PRO.",
        settings: "Gérez les préférences de votre compte STEM AI."
    };

    elements.secondaryDescription.textContent =
        descriptions[view] || "Votre espace personnel STEM AI.";

    const pageTitle = document.getElementById("pageTitle");

    if (pageTitle) {
        pageTitle.textContent = titles[view] || "STEM AI";
    }

}

/* ==========================================================
   PROFIL UTILISATEUR
========================================================== */

function initializeUserProfile() {

    const savedName = localStorage.getItem("stem_user_name");

    if (savedName) {

        elements.userName.textContent = savedName;

        elements.userAvatar.textContent =
            savedName.charAt(0).toUpperCase();

    }

}

function updateUserProfile(name, email) {

    if (name) {

        elements.userName.textContent = name;

        elements.userAvatar.textContent =
            name.charAt(0).toUpperCase();

        localStorage.setItem("stem_user_name", name);

    }

    if (email) {
        elements.userEmail.textContent = email;
    }

}

/* ==========================================================
   INITIALISATION DU CHAT
========================================================== */

function initializeChat() {

    elements.chatForm?.addEventListener("submit", event => {

        event.preventDefault();

        sendMessage();

    });

    elements.newChatBtn?.addEventListener("click", newConversation);

    document.querySelectorAll(".suggestion-card").forEach(button => {

        button.addEventListener("click", () => {

            const prompt = button.dataset.prompt;

            if (!prompt) return;

            elements.messageInput.value = prompt;

            sendMessage();

        });

    });

    elements.messageInput?.addEventListener("input", autoResizeTextarea);

}

function autoResizeTextarea() {

    const textarea = elements.messageInput;

    textarea.style.height = "auto";

    textarea.style.height =
        Math.min(textarea.scrollHeight, 180) + "px";

}

function newConversation() {

    state.messages = [];

    state.conversationId = null;

    elements.messagesContainer.innerHTML = "";

    elements.messagesContainer.style.display = "none";

    elements.welcomeScreen.style.display = "block";

    elements.messageInput.value = "";

    elements.messageInput.focus();

    navigateTo("chat");

    closeSidebar();

}

/* ==========================================================
   ENVOI D'UN MESSAGE
========================================================== */

async function sendMessage() {

    if (state.loading) return;

    const message = elements.messageInput.value.trim();

    if (!message) return;

    if (message.length > STEM_CONFIG.maxMessageLength) {

        showNotification(
            "Votre message est trop long.",
            "error"
        );

        return;

    }

    elements.messageInput.value = "";

    autoResizeTextarea();

    navigateTo("chat");

    elements.welcomeScreen.style.display = "none";

    elements.messagesContainer.style.display = "block";

    addMessage("user", message);

    state.messages.push({
        role: "user",
        content: message
    });

    setLoading(true);

    try {

        const response = await fetch(STEM_CONFIG.chatEndpoint, {

            method: "POST",

            headers: {
                "Content-Type": "application/json",
                "Accept": "application/json"
            },

            credentials: "same-origin",

            body: JSON.stringify({

                message: message,

                conversation_id: state.conversationId

            })

        });

        const data = await response.json().catch(() => ({}));

        if (!response.ok) {

            throw new Error(
                data.detail ||
                data.message ||
                "Impossible de contacter STEM AI."
            );

        }

        const answer =
            data.response ||
            data.answer ||
            data.message ||
            data.reply;

        if (!answer || typeof answer !== "string") {

            throw new Error(
                "Le serveur n'a pas retourné de réponse valide."
            );

        }

        if (data.conversation_id) {
            state.conversationId = data.conversation_id;
        }

        addMessage("assistant", answer);

        state.messages.push({
            role: "assistant",
            content: answer
        });

    } catch (error) {

        console.error("STEM AI CHAT ERROR:", error);

        addMessage(
            "assistant",
            "Je rencontre actuellement un problème de connexion au serveur STEM AI. Vérifiez que le service est disponible, puis réessayez.\n\nDétail : " +
            error.message
        );

    } finally {

        setLoading(false);

        elements.messageInput.focus();

    }

}

/* ==========================================================
   AFFICHAGE DES MESSAGES
========================================================== */

function addMessage(role, content) {

    const message = document.createElement("div");

    message.className = `message ${role}`;

    const avatar = document.createElement("div");

    avatar.className = "message-avatar";

    avatar.textContent =
        role === "assistant" ? "S" : "U";

    const contentBox = document.createElement("div");

    contentBox.className = "message-content";

    const roleLabel = document.createElement("div");

    roleLabel.className = "message-role";

    roleLabel.textContent =
        role === "assistant" ? "STEM AI" : "Vous";

    const text = document.createElement("div");

    text.className = "message-text";

    // textContent protège contre l'injection HTML.
    text.textContent = content;

    contentBox.appendChild(roleLabel);

    contentBox.appendChild(text);

    message.appendChild(avatar);

    message.appendChild(contentBox);

    elements.messagesContainer.appendChild(message);

    elements.messagesContainer.scrollTop =
        elements.messagesContainer.scrollHeight;

}

/* ==========================================================
   INDICATEUR DE GENERATION
========================================================== */

function setLoading(loading) {

    state.loading = loading;

    elements.sendBtn.disabled = loading;

    elements.messageInput.disabled = loading;

    elements.typingIndicator.hidden = !loading;

    if (loading) {

        elements.typingIndicator.style.display = "flex";

    } else {

        elements.typingIndicator.style.display = "none";

    }

}

/* ==========================================================
   SAISIE VOCALE
========================================================== */

function initializeVoiceRecognition() {

    const SpeechRecognition =
        window.SpeechRecognition ||
        window.webkitSpeechRecognition;

    if (!SpeechRecognition) {

        elements.voiceBtn?.addEventListener("click", () => {

            showNotification(
                "La saisie vocale n'est pas disponible sur ce navigateur.",
                "error"
            );

        });

        return;

    }

    state.recognition = new SpeechRecognition();

    state.recognition.lang = "fr-FR";

    state.recognition.continuous = false;

    state.recognition.interimResults = false;

    state.recognition.onresult = event => {

        const transcript =
            event.results[0][0].transcript;

        elements.messageInput.value =
            elements.messageInput.value
                ? elements.messageInput.value + " " + transcript
                : transcript;

        autoResizeTextarea();

    };

    state.recognition.onerror = event => {

        console.error("VOICE ERROR:", event.error);

        showNotification(
            "Erreur pendant la reconnaissance vocale.",
            "error"
        );

    };

    elements.voiceBtn?.addEventListener("click", () => {

        try {

            state.recognition.start();

            showNotification(
                "Parlez maintenant...",
                "success"
            );

        } catch (error) {

            console.error(error);

        }

    });

}

/* ==========================================================
   CLAVIER
========================================================== */

function initializeKeyboard() {

    elements.messageInput?.addEventListener("keydown", event => {

        if (
            event.key === "Enter" &&
            !event.shiftKey
        ) {

            event.preventDefault();

            sendMessage();

        }

    });

}

/* ==========================================================
   NOTIFICATIONS
========================================================== */

function showNotification(message, type = "success") {

    const notification = document.createElement("div");

    notification.className = "stem-notification";

    notification.textContent = message;

    notification.style.cssText = `
        position: fixed;
        top: 85px;
        right: 20px;
        z-index: 1000;
        max-width: 320px;
        padding: 13px 17px;
        border-radius: 10px;
        background: ${type === "error" ? "#572535" : "#183d3b"};
        border: 1px solid ${type === "error" ? "#a74760" : "#287c71"};
        color: white;
        font-size: 12px;
        box-shadow: 0 8px 25px rgba(0,0,0,.25);
    `;

    document.body.appendChild(notification);

    window.setTimeout(() => {

        notification.remove();

    }, 3500);

}

/* ==========================================================
   ETAT DE CONNEXION
========================================================== */

function setConnectionStatus(connected) {

    if (!elements.connectionStatus) return;

    elements.connectionStatus.textContent =
        connected ? "Connecté" : "Hors connexion";

}

/* ==========================================================
   EXPORT DES FONCTIONS
========================================================== */

window.STEM_AI = {

    newConversation,

    navigateTo,

    updateUserProfile,

    showNotification,

    setConnectionStatus,

    getVersion() {
        return STEM_CONFIG.version;
    }

};
  
