
/* ==========================================================
   STEM PLATFORM
   APPLICATION JAVASCRIPT
   VERSION 2.5.0
   MINIMAL CHAT INTERFACE
   ========================================================== */

"use strict";


/* ==========================================================
   1. CONFIGURATION
   ========================================================== */

const STEM_CONFIG = {
    appName: "STEM",
    version: "2.5.7",
    chatEndpoint: "/web/chat",
    infoEndpoint: "/platform/info",
    maxMessageLength: 12000,
    requestTimeout: 90000,
    fileRequestTimeout: 260000,
    storagePrefix: "stem_",
    maxConversations: 50
};


/* ==========================================================
   2. ÉLÉMENTS HTML
   ========================================================== */

const elements = {
    sidebar: document.getElementById("sidebar"),
    overlay: document.getElementById("sidebarOverlay"),

    menuToggle: document.getElementById("openSidebar"),
    closeSidebar: document.getElementById("closeSidebar"),

    newChatBtn: document.getElementById("newChatBtn"),
    exploreBtn: document.getElementById("exploreBtn"),
    pluginsBtn: document.getElementById("pluginsBtn"),
    settingsBtn: document.getElementById("settingsBtn"),
    academyBtn: document.getElementById("academyBtn"),
    shareBtn: document.getElementById("shareBtn"),
    attachBtn: document.getElementById("attachBtn"),
    photoBtn: document.getElementById("photoBtn"),
    attachmentInput: document.getElementById("attachmentInput"),
    photoInput: document.getElementById("photoInput"),
    attachmentPreview: document.getElementById("attachmentPreview"),

    conversationHistory: document.getElementById(
        "conversationHistory"
    ),

    welcomeScreen: document.getElementById("welcomeScreen"),
    messagesContainer: document.getElementById(
        "messagesContainer"
    ),

    chatForm: document.getElementById("chatForm"),
    messageInput: document.getElementById("messageInput"),

    sendBtn: document.getElementById("sendButton"),
    voiceBtn: document.getElementById("voiceBtn"),
    languageSelect: document.getElementById("conversationLanguage"),
    settingsOverlay: document.getElementById("settingsOverlay"),
    closeSettingsBtn: document.getElementById("closeSettingsBtn"),
    saveSettingsBtn: document.getElementById("saveSettingsBtn"),
    personalitySelect: document.getElementById("personalitySelect"),
    speechRate: document.getElementById("speechRate"),
    speechRateValue: document.getElementById("speechRateValue"),
    speakToggle: document.getElementById("speakToggle"),
    audioModeBtn: document.getElementById("audioModeBtn"),
    liveModeSettingsBtn: document.getElementById("liveModeSettingsBtn"),
    liveStatus: document.getElementById("liveStatus"),
    liveStatusText: document.getElementById("liveStatusText"),
    endLiveBtn: document.getElementById("endLiveBtn"),

    chatArea: document.getElementById("chatArea")
};


/* ==========================================================
   3. ÉTAT DE L'APPLICATION
   ========================================================== */

const state = {
    loading: false,
    messages: [],

    conversationId: null,
    localConversationId: null,

    conversations: [],

    recognition: null,
    voiceActive: false,
    mediaRecorder: null,
    voiceStream: null,
    audioChunks: [],
    voiceTranscript: "",
    voiceInterim: "",
    voiceRecognitionFailed: false,
    selectedFile: null,
    discardRecording: false,
    speechEnabled: false,
    liveMode: false,
    liveRecognition: null,
    liveRestartPending: false,

    abortController: null,
    requestNumber: 0,

    connection: false
};


/* ==========================================================
   4. STOCKAGE LOCAL
   ========================================================== */

function accountStorageKey(key) {
    const account = document.body?.dataset.accountId || "guest";
    return `${STEM_CONFIG.storagePrefix}account_${account}_${key}`;
}

function storageGet(key) {

    try {
        return localStorage.getItem(
            accountStorageKey(key)
        );

    } catch (error) {
        console.warn("STORAGE GET ERROR:", error);
        return null;
    }
}


function storageSet(key, value) {

    try {
        localStorage.setItem(
            accountStorageKey(key),
            value
        );

        return true;

    } catch (error) {
        console.warn("STORAGE SET ERROR:", error);
        return false;
    }
}


function generateId() {

    if (
        window.crypto &&
        typeof window.crypto.randomUUID === "function"
    ) {
        return window.crypto.randomUUID();
    }

    return (
        Date.now().toString(36) +
        Math.random().toString(36).substring(2)
    );
}


function validateConversation(item) {

    if (
        !item ||
        typeof item.id !== "string" ||
        !Array.isArray(item.messages)
    ) {
        return false;
    }

    if (
        typeof item.title !== "string" ||
        !Number.isFinite(item.updatedAt)
    ) {
        return false;
    }

    if (
        item.apiConversationId !== null &&
        item.apiConversationId !== undefined &&
        typeof item.apiConversationId !== "string"
    ) {
        return false;
    }

    return item.messages.every(message =>
        message &&
        ["user", "assistant"].includes(message.role) &&
        typeof message.content === "string" &&
        (message.attachment === undefined || message.attachment === null ||
            (typeof message.attachment === "object" && typeof message.attachment.name === "string"))
    );
}


/* ==========================================================
   5. INITIALISATION
   ========================================================== */

function initializeApp() {

    initializeNavigation();
    initializeChat();
    initializeVoiceRecognition();
    initializeSpeechOutput();
    initializeSettings();
    initializeLiveMode();
    initializeKeyboard();
    initializeConversationHistory();
    initializeAdditionalButtons();
    // L'historique central suit le compte, même sur un autre navigateur/appareil.
    syncServerHistory();

    // Chaque nouvelle ouverture démarre sur une page vierge.
    // Les conversations précédentes restent disponibles dans l'historique.
    newConversation();

    // Sauvegarde de sécurité avant fermeture, actualisation ou mise en arrière-plan.
    window.addEventListener("pagehide", persistCurrentConversation);
    document.addEventListener("visibilitychange", () => {
        if (document.visibilityState === "hidden") {
            persistCurrentConversation();
        }
    });

    checkConnection();

    console.log(
        `${STEM_CONFIG.appName} ${STEM_CONFIG.version} initialisé.`
    );
}


if (document.readyState === "loading") {

    document.addEventListener(
        "DOMContentLoaded",
        initializeApp,
        { once: true }
    );

} else {

    initializeApp();
}


/* ==========================================================
   6. NAVIGATION
   ========================================================== */

function initializeNavigation() {

    elements.menuToggle?.addEventListener(
        "click",
        openSidebar
    );

    elements.closeSidebar?.addEventListener(
        "click",
        closeSidebar
    );

    elements.overlay?.addEventListener(
        "click",
        closeSidebar
    );

    elements.newChatBtn?.addEventListener(
        "click",
        newConversation
    );

    elements.exploreBtn?.addEventListener(
        "click",
        () => {
            closeSidebar();
            window.location.href = "/discover";
        }
    );

    elements.pluginsBtn?.addEventListener(
        "click",
        () => {
            closeSidebar();

            showNotification(
                "L'espace Plugins sera disponible après son intégration."
            );
        }
    );

    elements.academyBtn?.addEventListener("click", openAcademy);

    elements.settingsBtn?.addEventListener("click", () => {
        closeSidebar();
        openSettings();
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


/* ==========================================================
   7. BOUTONS SUPPLÉMENTAIRES
   ========================================================== */

function initializeAdditionalButtons() {

    elements.attachBtn?.addEventListener("click", () => elements.attachmentInput?.click());
    elements.photoBtn?.addEventListener("click", () => elements.photoInput?.click());

    elements.attachmentInput?.addEventListener("change", event => {
        const file = event.target.files?.[0];
        if (file) selectAttachment(file);
        event.target.value = "";
    });
    elements.photoInput?.addEventListener("change", event => {
        const file = event.target.files?.[0];
        if (file) selectAttachment(file);
        event.target.value = "";
    });

    elements.shareBtn?.addEventListener(
        "click",
        shareConversation
    );
}


async function shareConversation() {

    const shareData = {
        title: "STEM",
        text: "Découvrez STEM, votre assistant intelligent.",
        url: window.location.href
    };

    try {

        if (navigator.share) {

            await navigator.share(shareData);

        } else if (navigator.clipboard?.writeText) {

            await navigator.clipboard.writeText(
                window.location.href
            );

            showNotification("Lien copié.");

        } else {

            showNotification(
                "Le partage n'est pas disponible.",
                "error"
            );
        }

    } catch (error) {

        if (error.name !== "AbortError") {

            console.error("SHARE ERROR:", error);

            showNotification(
                "Impossible de partager le lien.",
                "error"
            );
        }
    }
}


/* ==========================================================
   8. INITIALISATION DU CHAT
   ========================================================== */

function initializeChat() {

    elements.chatForm?.addEventListener(
        "submit",
        event => {
            event.preventDefault();
            sendMessage();
        }
    );

    elements.messageInput?.addEventListener(
        "input",
        autoResizeTextarea
    );
}


function autoResizeTextarea() {

    const textarea = elements.messageInput;

    if (!textarea) return;

    textarea.style.height = "auto";

    textarea.style.height =
        Math.min(textarea.scrollHeight, 180) + "px";
}


/* ==========================================================
   9. ANNULATION DES REQUÊTES
   ========================================================== */

function cancelCurrentRequest() {

    state.requestNumber++;

    if (state.abortController) {

        state.abortController.abort();
        state.abortController = null;
    }

    setLoading(false);
}


/* ==========================================================
   10. NOUVELLE CONVERSATION
   ========================================================== */

function newConversation() {

    // Avant de vider l'écran, archiver la discussion active.
    // Cela protège aussi les changements de page déclenchés par l'utilisateur.
    if (state.messages.length > 0) saveConversation();

    cancelCurrentRequest();

    stopVoiceRecognition();
    state.selectedFile = null;
    renderAttachmentPreview();

    state.messages = [];
    state.conversationId = null;
    state.localConversationId = null;

    if (elements.messagesContainer) {
        elements.messagesContainer.replaceChildren();
    }

    if (elements.welcomeScreen) {
        elements.welcomeScreen.style.display = "flex";
    }

    if (elements.messageInput) {

        elements.messageInput.value = "";
        elements.messageInput.style.height = "auto";
        // Ne pas ouvrir automatiquement le clavier lors d'une nouvelle page.
    }

    closeSidebar();

    renderConversationHistory();
    scrollChatToBottom();
}


/* ==========================================================
   11. HISTORIQUE DES CONVERSATIONS
   ========================================================== */

function initializeConversationHistory() {

    const saved = storageGet("conversations");

    if (!saved) {
        state.conversations = [];
        renderConversationHistory();
        return;
    }

    try {

        const parsed = JSON.parse(saved);

        if (Array.isArray(parsed)) {

            state.conversations = parsed
                .filter(validateConversation)
                .sort((a, b) => b.updatedAt - a.updatedAt)
                .slice(0, STEM_CONFIG.maxConversations);

        } else {

            state.conversations = [];
        }

    } catch (error) {

        console.error("HISTORY RESTORE ERROR:", error);

        state.conversations = [];
    }

    renderConversationHistory();
}


async function syncServerHistory() {
    try {
        const response = await fetch("/web/history", {
            method: "GET",
            credentials: "same-origin",
            headers: { "Accept": "application/json" }
        });
        if (response.status === 401) return;
        if (!response.ok) throw new Error(`HTTP ${response.status}`);

        const data = await response.json();
        const rows = Array.isArray(data.history) ? data.history : [];
        const messages = rows
            .filter(row => row && ["user", "assistant"].includes(row.role))
            .map(row => ({ role: row.role, content: String(row.content || "") }))
            .filter(row => row.content.trim());
        if (!messages.length) return;

        const account = document.body?.dataset.accountId || "account";
        const remoteId = `server-history-${account}`;
        const firstUser = messages.find(row => row.role === "user");
        const remoteConversation = {
            id: remoteId,
            apiConversationId: null,
            title: `Historique synchronisé · ${firstUser ? firstUser.content.slice(0, 34) : "Conversations"}`,
            messages,
            updatedAt: Date.now(),
            serverBacked: true
        };

        const index = state.conversations.findIndex(item => item.id === remoteId);
        if (index >= 0) state.conversations[index] = remoteConversation;
        else state.conversations.unshift(remoteConversation);
        state.conversations.sort((a, b) => b.updatedAt - a.updatedAt);
        state.conversations = state.conversations.slice(0, STEM_CONFIG.maxConversations);
        storageSet("conversations", JSON.stringify(state.conversations));
        renderConversationHistory();
    } catch (error) {
        // Une indisponibilité temporaire du serveur ne doit jamais effacer l'historique local.
        console.warn("SERVER HISTORY SYNC ERROR:", error);
    }
}


function saveConversation() {

    if (state.messages.length === 0) return;

    if (!state.localConversationId) {
        state.localConversationId = generateId();
    }

    const firstUserMessage = state.messages.find(
        item => item.role === "user"
    );

    const title = firstUserMessage
        ? (firstUserMessage.content || firstUserMessage.attachment?.name || "Fichier joint").slice(0, 48)
        : "Nouvelle conversation";

    const conversation = {
        id: state.localConversationId,
        apiConversationId: state.conversationId,
        title: title,
        messages: state.messages.map(item => ({
            role: item.role,
            content: item.content,
            ...(item.attachment ? { attachment: item.attachment } : {})
        })),
        updatedAt: Date.now()
    };

    const existingIndex = state.conversations.findIndex(
        item => item.id === state.localConversationId
    );

    if (existingIndex >= 0) {

        state.conversations[existingIndex] = conversation;

    } else {

        state.conversations.unshift(conversation);
    }

    state.conversations.sort(
        (a, b) => b.updatedAt - a.updatedAt
    );

    state.conversations = state.conversations.slice(
        0,
        STEM_CONFIG.maxConversations
    );

    storageSet(
        "conversations",
        JSON.stringify(state.conversations)
    );

    renderConversationHistory();
}


function renderConversationHistory() {

    const container = elements.conversationHistory;

    if (!container) return;

    container.replaceChildren();

    if (state.conversations.length === 0) {

        const empty = document.createElement("p");

        empty.className = "empty-history";
        empty.textContent =
            "Vos conversations apparaîtront ici.";

        container.appendChild(empty);

        return;
    }

    state.conversations.forEach(conversation => {

        const button = document.createElement("button");

        button.type = "button";
        button.className = "history-item";

        if (
            conversation.id === state.localConversationId
        ) {
            button.classList.add("active");
        }

        const icon = document.createElement("span");
        icon.textContent = "◈";

        const title = document.createElement("span");
        title.textContent = conversation.title;

        button.append(icon, title);

        button.addEventListener(
            "click",
            () => loadConversation(conversation.id)
        );

        container.appendChild(button);
    });
}


function loadConversation(id) {

    const conversation = state.conversations.find(
        item => item.id === id
    );

    if (!conversation) return;

    cancelCurrentRequest();
    stopVoiceRecognition();

    state.localConversationId = conversation.id;

    state.conversationId =
        conversation.apiConversationId || null;

    state.messages = conversation.messages.map(item => ({
        role: item.role,
        content: item.content,
        ...(item.attachment ? { attachment: item.attachment } : {})
    }));

    if (elements.welcomeScreen) {
        elements.welcomeScreen.style.display = "none";
    }

    if (elements.messagesContainer) {

        elements.messagesContainer.replaceChildren();

        state.messages.forEach(item => {
            addMessage(item.role, item.content, item.attachment || null);
        });
    }

    renderConversationHistory();

    closeSidebar();
    scrollChatToBottom();
}


function restoreConversation() {

    if (state.conversations.length === 0) return;

    loadConversation(state.conversations[0].id);
}


function persistCurrentConversation() {

    // N'enregistre rien si la page est déjà vierge.
    if (state.messages.length > 0) {
        saveConversation();
    }
}


/* ==========================================================
   12. ENVOI DES MESSAGES
   ========================================================== */

async function sendMessage(overrideMessage = null) {

    if (state.loading) return;

    const input = elements.messageInput;

    if (!input) return;

    const message = overrideMessage !== null ? String(overrideMessage).trim() : input.value.trim();
    const selectedFile = state.selectedFile;

    if (!message && !selectedFile) return;

    if (message.length > STEM_CONFIG.maxMessageLength) {

        showNotification(
            "Votre message dépasse la longueur autorisée.",
            "error"
        );

        return;
    }

    if (overrideMessage === null) input.value = "";
    autoResizeTextarea();

    if (elements.welcomeScreen) {
        elements.welcomeScreen.style.display = "none";
    }

    const attachmentMeta = selectedFile ? {
        name: selectedFile.name || "Fichier joint",
        type: getFileMimeType(selectedFile),
        size: Number(selectedFile.size || 0)
    } : null;

    addMessage("user", message, attachmentMeta, selectedFile);

    state.messages.push({
        role: "user",
        content: message,
        ...(attachmentMeta ? { attachment: attachmentMeta } : {})
    });

    saveConversation();

    setLoading(true);

    const requestId = ++state.requestNumber;

    const controller = new AbortController();

    state.abortController = controller;

    const timeout = window.setTimeout(
        () => controller.abort(),
        selectedFile ? STEM_CONFIG.fileRequestTimeout : STEM_CONFIG.requestTimeout
    );

    try {

        let endpoint = STEM_CONFIG.chatEndpoint;
        let requestOptions;

        if (selectedFile) {
            const formData = new FormData();
            formData.append("file", selectedFile, selectedFile.name || "fichier");
            formData.append("message", messageWithPreferences(message || "Analyse ce fichier et explique son contenu."));
            formData.append("language", elements.languageSelect?.value || "fr-FR");
            endpoint = "/web/analyze";
            requestOptions = {
                method: "POST",
                credentials: "same-origin",
                signal: controller.signal,
                body: formData
            };
        } else {
            requestOptions = {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Accept": "application/json"
                },
                credentials: "same-origin",
                signal: controller.signal,
                body: JSON.stringify({ message: messageWithPreferences(message), conversation_id: state.conversationId, language: elements.languageSelect?.value || "fr-FR" })
            };
        }

        const response = await fetch(endpoint, requestOptions);

        const data = await response.json().catch(
            () => ({})
        );

        if (requestId !== state.requestNumber) return;

        if (!response.ok) {

            const detail =
                data.detail ||
                data.message ||
                `Erreur HTTP ${response.status}`;

            throw new Error(
                typeof detail === "string"
                    ? detail
                    : "Une erreur est survenue sur le serveur."
            );
        }

        const answer =
            data.answer ||
            data.response ||
            data.reply;

        if (
            typeof answer !== "string" ||
            !answer.trim()
        ) {
            throw new Error(
                "STEM n'a pas retourné de réponse valide."
            );
        }

        if (
            data.conversation_id !== undefined &&
            data.conversation_id !== null
        ) {
            state.conversationId = data.conversation_id;
        }

        addMessage("assistant", answer);
        if (state.speechEnabled || state.liveMode) speakText(answer);

        if (selectedFile) {
            state.selectedFile = null;
            renderAttachmentPreview();
        }

        state.messages.push({
            role: "assistant",
            content: answer
        });

        saveConversation();

        setConnectionStatus(true);

    } catch (error) {

        if (requestId !== state.requestNumber) return;

        console.error("STEM CHAT ERROR:", error);

        const errorMessage = error.name === "AbortError"
            ? (selectedFile
                ? "L’analyse du fichier a dépassé le délai d’attente. Le fichier est conservé : tu peux réessayer. Vérifie également les journaux Render si le problème persiste."
                : "La requête a expiré ou a été annulée.")
            : (error.message || "Une erreur de connexion est survenue.");

        // Une erreur doit rester visible dans le fil, pas seulement dans une notification éphémère.
        addMessage("assistant", `Je n’ai pas pu terminer cette demande. ${errorMessage}`);
        showNotification(errorMessage, "error");

        setConnectionStatus(false);

    } finally {

        window.clearTimeout(timeout);

        if (requestId === state.requestNumber) {

            state.abortController = null;

            setLoading(false);

            elements.messageInput?.focus();
        }
    }
}


/* ==========================================================
   13. AFFICHAGE DES MESSAGES
   ========================================================== */

function addMessage(role, content, attachment = null, fileObject = null) {

    const container = elements.messagesContainer;
    if (!container) return;

    const message = document.createElement("article");
    message.className = `message ${role}`;

    const contentBox = document.createElement("div");
    contentBox.className = "message-content";

    if (attachment) {
        const card = document.createElement("div");
        card.className = "message-attachment-card";
        card.setAttribute("aria-label", `Fichier joint : ${attachment.name || "fichier"}`);

        const mime = attachment.type || "application/octet-stream";
        if (mime.startsWith("image/") && fileObject && window.URL?.createObjectURL) {
            const image = document.createElement("img");
            image.className = "message-attachment-image";
            image.alt = attachment.name || "Image envoyée";
            image.loading = "lazy";
            const objectUrl = URL.createObjectURL(fileObject);
            image.addEventListener("load", () => URL.revokeObjectURL(objectUrl), { once: true });
            image.addEventListener("error", () => {
                URL.revokeObjectURL(objectUrl);
                image.remove();
            }, { once: true });
            image.src = objectUrl;
            card.appendChild(image);
        } else {
            const icon = document.createElement("span");
            icon.className = "message-attachment-icon";
            icon.textContent = mime.startsWith("image/") ? "▧" : mime === "application/pdf" ? "PDF" : mime.includes("spreadsheet") || mime === "text/csv" ? "XLS" : mime.includes("presentation") ? "PPT" : mime.includes("wordprocessing") ? "DOC" : mime.startsWith("audio/") ? "♫" : mime.startsWith("video/") ? "▶" : "▤";
            card.appendChild(icon);
        }

        const details = document.createElement("span");
        details.className = "message-attachment-details";
        const filename = document.createElement("strong");
        filename.className = "message-attachment-name";
        filename.textContent = attachment.name || "Fichier joint";
        const metadata = document.createElement("small");
        metadata.textContent = `${mime.startsWith("image/") ? "Image" : mime === "application/pdf" ? "Document PDF" : mime.startsWith("audio/") ? "Audio" : mime.startsWith("video/") ? "Vidéo" : "Document"} · ${formatFileSize(attachment.size || 0)}`;
        details.append(filename, metadata);
        card.appendChild(details);
        contentBox.appendChild(card);
    }

    if (content) {
        const text = document.createElement("div");
        text.className = "message-text";
        if (role === "assistant") {
            text.innerHTML = formatAssistantMessage(content);
        } else {
            text.textContent = content;
            text.style.whiteSpace = "pre-wrap";
        }
        contentBox.appendChild(text);
    }

    message.appendChild(contentBox);
    container.appendChild(message);
    scrollChatToBottom();
}


function scrollChatToBottom() {

    if (!elements.chatArea) return;

    requestAnimationFrame(() => {

        elements.chatArea.scrollTop =
            elements.chatArea.scrollHeight;
    });
}


/* ==========================================================
   14. INDICATEUR DE CHARGEMENT
   ========================================================== */

function setLoading(loading) {

    state.loading = loading;

    if (elements.sendBtn) {
        elements.sendBtn.disabled = loading;
    }

    if (elements.messageInput) {
        elements.messageInput.disabled = loading;
    }

    let indicator = document.getElementById(
        "stemTypingIndicator"
    );

    if (loading) {

        if (!indicator && elements.messagesContainer) {

            indicator = document.createElement("div");

            indicator.id = "stemTypingIndicator";
            indicator.className = "message assistant";

            const dots = document.createElement("div");

            dots.className = "typing-indicator";

            for (let i = 0; i < 3; i++) {

                const dot = document.createElement("span");
                dots.appendChild(dot);
            }

            indicator.append(dots);

            elements.messagesContainer.appendChild(
                indicator
            );
        }

        scrollChatToBottom();

    } else {

        indicator?.remove();
    }
}


/* ==========================================================
   STEM ACADEMY — FORMATION ET ATTESTATION
   ========================================================== */

const ACADEMY_COURSE = {
    id: "ia-fondamentaux-01",
    title: "Les fondamentaux de l'intelligence artificielle",
    duration: "45 minutes",
    lessons: [
        {title:"Comprendre l'IA", body:"L'intelligence artificielle regroupe des méthodes informatiques capables d'effectuer des tâches qui demandent habituellement des capacités humaines : reconnaître des formes, comprendre du langage, classer des informations ou produire du contenu. Une IA n'est pas consciente : elle calcule des résultats à partir de données et de modèles."},
        {title:"Comprendre l'IA générative", body:"Une IA générative produit du texte, des images, du code ou d'autres contenus à partir d'une consigne. Elle prédit des éléments plausibles selon son entraînement. Une réponse fluide n'est pas automatiquement vraie : il faut vérifier les faits importants."},
        {title:"Bien utiliser l'IA", body:"Donnez un objectif clair, un contexte utile, des contraintes et le format attendu. Évitez de partager des mots de passe ou des données confidentielles. Vérifiez les sources, les calculs et les décisions sensibles. L'humain reste responsable de l'utilisation du résultat."}
    ],
    questions: [
        {q:"Une IA générative sert principalement à…", a:["Produire du contenu à partir d'une consigne","Garantir que chaque information est vraie","Remplacer toute décision humaine"], correct:0},
        {q:"Une réponse fluide d'une IA est…", a:["Toujours exacte","À vérifier lorsque l'enjeu est important","Une preuve de conscience"], correct:1},
        {q:"Une bonne consigne doit idéalement contenir…", a:["Seulement un mot","Un objectif, du contexte et le format attendu","Un mot de passe"], correct:1}
    ]
};

function academyProgressKey(){ return `academy_${ACADEMY_COURSE.id}`; }
function academyGetProgress(){
    try{
        const progress=JSON.parse(localStorage.getItem(accountStorageKey(academyProgressKey()))||"{}");
        // Les anciens certificats locaux n'ont pas de référence serveur.
        // L'apprenant repasse l'évaluation pour obtenir une référence vérifiable.
        if(progress.completed && !/^STEM-\d{4}-[A-F0-9]{12}$/.test(progress.serial||"")){
            progress.completed=false;
            progress.lesson=3;
            progress.legacyCertificate=true;
            localStorage.setItem(accountStorageKey(academyProgressKey()),JSON.stringify(progress));
        }
        return progress;
    }catch(_){return {};}
}
function academySaveProgress(value){ try{localStorage.setItem(accountStorageKey(academyProgressKey()),JSON.stringify(value));}catch(e){showNotification("Impossible d'enregistrer la progression sur cet appareil.","error");}}

function openAcademy(){
    closeSidebar();
    const root=document.getElementById("academyRoot"); if(!root)return;
    const progress=academyGetProgress();
    root.innerHTML=`<div class="academy-backdrop" id="academyBackdrop"><section class="academy-panel" role="dialog" aria-modal="true" aria-labelledby="academyTitle"><header class="academy-header"><div><span class="academy-eyebrow">APPRENTISSAGE • STEM</span><h2 id="academyTitle">STEM Academy</h2><p>Apprenez, pratiquez et validez vos compétences.</p></div><button class="academy-close" id="academyClose" aria-label="Fermer">×</button></header><div class="academy-course"><div class="academy-course-mark">✦</div><div class="academy-course-main"><span class="academy-tag">FORMATION • DÉBUTANT</span><h3>${ACADEMY_COURSE.title}</h3><p>3 leçons · ${ACADEMY_COURSE.duration} · Évaluation finale</p><div class="academy-progress"><span style="width:${progress.completed?100:(progress.lesson||0)/3*100}%"></span></div><small>${progress.completed?"Formation validée":"Progression : "+(progress.lesson||0)+"/3 leçons"}</small></div></div><div id="academyContent"></div></section></div>`;
    document.getElementById("academyClose").onclick=closeAcademy;
    document.getElementById("academyBackdrop").addEventListener("click",e=>{if(e.target.id==="academyBackdrop")closeAcademy();});
    renderAcademyContent();
}
function closeAcademy(){document.getElementById("academyRoot")?.replaceChildren();}
function renderAcademyContent(){
    const host=document.getElementById("academyContent"); if(!host)return;
    const p=academyGetProgress();
    if((p.lesson||0)>=3 && !p.completed){startAcademyQuiz();return;}
    if(p.completed){host.innerHTML=`<div class="academy-success"><div class="academy-success-icon">✓</div><h3>Formation validée</h3><p>Résultat : ${p.score}/${ACADEMY_COURSE.questions.length} bonnes réponses. Votre attestation est prête.</p><button class="academy-primary" id="certificateBtn">Voir mon certificat</button></div>`;document.getElementById("certificateBtn").onclick=printAcademyCertificate;return;}
    const n=Math.min(p.lesson||0,2); const lesson=ACADEMY_COURSE.lessons[n];
    if(n<3){host.innerHTML=`<div class="academy-lesson"><div class="academy-step">LEÇON ${n+1} / 3</div><h3>${lesson.title}</h3><p>${lesson.body}</p><button class="academy-primary" id="nextLesson">${n===2?"Passer à l'évaluation":"Leçon suivante"}<span>→</span></button></div>`;document.getElementById("nextLesson").onclick=()=>{if(n===2){academySaveProgress({lesson:3});startAcademyQuiz();}else{academySaveProgress({lesson:n+1});renderAcademyContent();}};return;}
}
function startAcademyQuiz(){
    const host=document.getElementById("academyContent");if(!host)return;
    const legacyNote=academyGetProgress().legacyCertificate?'<p class="academy-note">Pour obtenir une attestation inscrite au registre central STEM, veuillez repasser cette évaluation.</p>':'';
    host.innerHTML=`<div class="academy-lesson">${legacyNote}<div class="academy-step">ÉVALUATION FINALE</div><h3>Vérifiez vos acquis</h3><form id="academyQuiz">${ACADEMY_COURSE.questions.map((q,i)=>`<fieldset class="academy-question"><legend>${i+1}. ${q.q}</legend>${q.a.map((a,j)=>`<label><input type="radio" name="q${i}" value="${j}" required> ${a}</label>`).join("")}</fieldset>`).join("")}<button class="academy-primary" type="submit">Valider mes réponses</button></form></div>`;
    document.getElementById("academyQuiz").onsubmit=async e=>{
        e.preventDefault();
        let score=0;
        ACADEMY_COURSE.questions.forEach((q,i)=>{
            if(Number(new FormData(e.target).get(`q${i}`))===q.correct)score++;
        });
        if(score!==ACADEMY_COURSE.questions.length){
            showNotification(`Résultat : ${score}/${ACADEMY_COURSE.questions.length}. Relisez les leçons et recommencez.`,"error");
            return;
        }
        const submit=e.target.querySelector('button[type="submit"]');
        if(submit){submit.disabled=true;submit.textContent="Enregistrement du certificat…";}
        try{
            const response=await fetch("/web/academy/certificates",{
                method:"POST",
                credentials:"same-origin",
                headers:{"Content-Type":"application/json"},
                body:JSON.stringify({
                    course_id:ACADEMY_COURSE.id,
                    answers:ACADEMY_COURSE.questions.map((q,i)=>Number(new FormData(e.target).get(`q${i}`)))
                })
            });
            const data=await response.json();
            if(!response.ok || data.status!=="issued" || !data.certificate){
                throw new Error(data.detail||"Le registre STEM n'a pas confirmé le certificat.");
            }
            const cert=data.certificate;
            academySaveProgress({
                lesson:3,completed:true,score,
                serial:cert.certificate_code,
                name:cert.learner_name,
                date:cert.issued_at,
                verificationPath:data.verification_path
            });
            renderAcademyContent();
        }catch(error){
            if(submit){submit.disabled=false;submit.textContent="Valider mes réponses";}
            showNotification(error.message||"Impossible d'enregistrer le certificat sur le serveur.","error");
        }
    };
}
function printAcademyCertificate(){
    const p=academyGetProgress();if(!p.completed)return;
    const w=window.open("","_blank");if(!w){showNotification("Autorisez les fenêtres pop-up pour imprimer le certificat.","error");return;}
    const date=new Date(p.date).toLocaleDateString("fr-FR");
    w.document.write(`<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>Certificat STEM Academy</title><style>*{box-sizing:border-box}body{margin:0;background:#f2f3f5;font-family:Georgia,serif;color:#172033}.sheet{width: min(1100px,94vw);min-height:760px;margin:35px auto;background:white;border:14px double #b28b45;padding:65px;text-align:center;position:relative}.brand{font:700 15px Arial;letter-spacing:5px;color:#8b6a2e}.eyebrow{margin-top:65px;letter-spacing:7px;color:#8b6a2e;font:13px Arial}.title{font-size:48px;margin:18px 0}.name{font-size:38px;font-style:italic;border-bottom:1px solid #b28b45;padding:15px}.course{font-size:22px;line-height:1.5;margin:30px auto;max-width:760px}.seal{margin:35px auto;border:2px solid #b28b45;border-radius:50%;width:112px;height:112px;display:grid;place-items:center;color:#8b6a2e;font: bold 13px Arial}.meta{font:12px Arial;color:#596273;margin-top:35px}.issuer{font:bold 16px Arial;letter-spacing:2px;margin-top:30px}@media print{body{background:white}.sheet{margin:0;width:100%;min-height:100vh;box-shadow:none}}</style></head><body><main class="sheet"><div class="brand">STEM ACADEMY</div><div class="eyebrow">CERTIFICAT DE RÉUSSITE</div><h1 class="title">Attestation de formation</h1><p>Ce certificat est décerné à</p><div class="name">${escapeCertificate(p.name)}</div><p class="course">Pour avoir suivi et réussi la formation<br><strong>${escapeCertificate(ACADEMY_COURSE.title)}</strong><br>avec un résultat de ${p.score}/3.</p><div class="seal">FORMATION<br>VALIDÉE</div><div class="issuer">MKZ ENTREPRISE</div><img src="${window.location.origin}/certificates/qr/${encodeURIComponent(p.serial)}" alt="QR code de vérification" style="width:116px;height:116px;object-fit:contain;margin:12px auto"><div class="meta">Délivré le ${date} · Référence ${escapeCertificate(p.serial)}<br>Vérification publique : ${escapeCertificate(new URL(p.verificationPath||("/certificates/verify/"+p.serial),window.location.origin).href)}</div></main><script>window.onload=()=>window.print()<\/script></body></html>`);w.document.close();
}
function escapeCertificate(value){return String(value||"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}

/* ==========================================================
   15. ENREGISTREMENT VOCAL ET TRANSCRIPTION IA
   ========================================================== */

/* ==========================================================
   15. VOIX, LANGUES ET MODE LIVE
   ========================================================== */

function initializeSettings() {
    const savedLanguage = storageGet("conversation_language") || "fr-FR";
    const savedPersonality = storageGet("personality") || "balanced";
    const savedRate = Number(storageGet("speech_rate") || 1);
    if (elements.languageSelect) elements.languageSelect.value = savedLanguage;
    if (elements.personalitySelect) elements.personalitySelect.value = savedPersonality;
    if (elements.speechRate) elements.speechRate.value = String(Math.min(1.5, Math.max(0.75, savedRate)));
    updateSpeechRateLabel();
    elements.closeSettingsBtn?.addEventListener("click", closeSettings);
    elements.settingsOverlay?.addEventListener("click", event => { if (event.target === elements.settingsOverlay) closeSettings(); });
    elements.saveSettingsBtn?.addEventListener("click", () => {
        storageSet("conversation_language", elements.languageSelect?.value || "fr-FR");
        storageSet("personality", elements.personalitySelect?.value || "balanced");
        storageSet("speech_rate", String(Number(elements.speechRate?.value || 1)));
        if (state.recognition) state.recognition.lang = elements.languageSelect?.value || "fr-FR";
        if (state.liveRecognition) state.liveRecognition.lang = elements.languageSelect?.value || "fr-FR";
        updateSpeechRateLabel();
        closeSettings();
        showNotification("Paramètres enregistrés.");
    });
    elements.speechRate?.addEventListener("input", updateSpeechRateLabel);
}

function openSettings() {
    if (!elements.settingsOverlay) return;
    elements.settingsOverlay.hidden = false;
    elements.settingsOverlay.setAttribute("aria-hidden", "false");
}

function closeSettings() {
    if (!elements.settingsOverlay) return;
    elements.settingsOverlay.hidden = true;
    elements.settingsOverlay.setAttribute("aria-hidden", "true");
}

function updateSpeechRateLabel() {
    if (elements.speechRateValue) elements.speechRateValue.textContent = `${Number(elements.speechRate?.value || 1).toFixed(2).replace(".", ",")}×`;
}

function personalityInstruction() {
    const choices = {
        balanced: "Adopte une personnalité équilibrée : naturelle, claire, respectueuse et précise.",
        friendly: "Adopte une personnalité amicale et naturelle, chaleureuse sans familiarité excessive.",
        professional: "Adopte une personnalité professionnelle, concise, structurée et directe.",
        teacher: "Adopte une personnalité pédagogique et patiente : explique progressivement et donne des exemples utiles.",
        creative: "Adopte une personnalité créative et expressive, tout en restant exacte et utile."
    };
    return choices[storageGet("personality") || "balanced"] || choices.balanced;
}

function messageWithPreferences(message) {
    return `[Préférences de réponse : ${personalityInstruction()} Réponds dans la langue choisie dans les paramètres, sauf demande contraire. Ces préférences ne remplacent pas les règles de sécurité.]\n\n${message}`;
}

function initializeSpeechOutput() {
    const saved = storageGet("speech_enabled");
    state.speechEnabled = saved === "true";
    updateSpeakButton();
    elements.speakToggle?.addEventListener("click", () => {
        state.speechEnabled = !state.speechEnabled;
        storageSet("speech_enabled", String(state.speechEnabled));
        updateSpeakButton();
        if (!state.speechEnabled) window.speechSynthesis?.cancel();
        showNotification(state.speechEnabled ? "Lecture vocale activée." : "Lecture vocale désactivée.");
    });

}

function updateSpeakButton() {
    if (!elements.speakToggle) return;
    elements.speakToggle.setAttribute("aria-pressed", String(state.speechEnabled));
    elements.speakToggle.classList.toggle("active", state.speechEnabled);
    elements.speakToggle.title = state.speechEnabled ? "Désactiver la lecture vocale" : "Lire les réponses à voix haute";
}

function speakText(value) {
    if (!window.speechSynthesis || !window.SpeechSynthesisUtterance) {
        showNotification("La synthèse vocale n'est pas disponible sur ce navigateur.", "error");
        return;
    }
    const plain = String(value || "").replace(/```[\s\S]*?```/g, " bloc de code. ").replace(/[#*_>`]/g, " ").replace(/\s+/g, " ").trim();
    if (!plain) return;
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(plain.slice(0, 12000));
    utterance.lang = elements.languageSelect?.value || "fr-FR";
    utterance.rate = Math.min(1.5, Math.max(0.75, Number(storageGet("speech_rate") || 1)));
    utterance.pitch = 1;
    const voices = window.speechSynthesis.getVoices();
    const prefix = utterance.lang.split("-")[0].toLowerCase();
    const voice = voices.find(item => item.lang?.toLowerCase() === utterance.lang.toLowerCase()) || voices.find(item => item.lang?.toLowerCase().startsWith(prefix));
    if (voice) utterance.voice = voice;
    utterance.onend = () => { if (state.liveMode) window.setTimeout(safeStartLiveRecognition, 120); };
    utterance.onerror = () => { if (state.liveMode) window.setTimeout(safeStartLiveRecognition, 250); };
    window.speechSynthesis.speak(utterance);
}

function initializeLiveMode() {
    elements.audioModeBtn?.addEventListener("click", startLiveMode);
    elements.liveModeSettingsBtn?.addEventListener("click", () => {
        closeSettings();
        startLiveMode();
    });
    elements.endLiveBtn?.addEventListener("click", stopLiveMode);
}

function startLiveMode() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition || !window.speechSynthesis) {
        showNotification("Le Mode Live nécessite un navigateur compatible avec la reconnaissance et la synthèse vocales.", "error");
        return;
    }
    if (state.liveMode) return;
    state.liveMode = true;
    state.speechEnabled = true;
    updateSpeakButton();
    elements.liveStatus.hidden = false;
    elements.liveStatusText.textContent = "Je vous écoute…";
    elements.audioModeBtn?.classList.add("active");
    if (elements.liveModeSettingsBtn) elements.liveModeSettingsBtn.textContent = "En cours…";
    const recognition = new SpeechRecognition();
    state.liveRecognition = recognition;
    recognition.lang = elements.languageSelect?.value || "fr-FR";
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.onresult = async event => {
        const last = event.results[event.results.length - 1];
        if (!last?.isFinal || !last[0]?.transcript?.trim() || state.loading) return;
        const transcript = last[0].transcript.trim();
        elements.liveStatusText.textContent = "STEM réfléchit…";
        recognition.stop();
        await sendMessage(transcript);
        if (state.liveMode) {
            elements.liveStatusText.textContent = "Je vous écoute…";
            window.setTimeout(() => { if (state.liveMode) safeStartLiveRecognition(); }, 180);
        }
    };
    recognition.onerror = event => {
        if (event.error !== "no-speech" && event.error !== "aborted") {
            elements.liveStatusText.textContent = "Problème de microphone";
            showNotification("La reconnaissance vocale a rencontré un problème.", "error");
        }
    };
    recognition.onend = () => {
        if (state.liveMode && !state.loading && !window.speechSynthesis.speaking) {
            window.setTimeout(() => { if (state.liveMode) safeStartLiveRecognition(); }, 180);
        }
    };
    safeStartLiveRecognition();
}

function safeStartLiveRecognition() {
    if (!state.liveMode || !state.liveRecognition || state.loading || window.speechSynthesis?.speaking) return;
    try { state.liveRecognition.start(); } catch (error) { /* start may already be active */ }
}

function stopLiveMode() {
    state.liveMode = false;
    try { state.liveRecognition?.stop(); } catch (error) { /* already stopped */ }
    state.liveRecognition = null;
    window.speechSynthesis?.cancel();
    if (elements.liveStatus) elements.liveStatus.hidden = true;
    elements.audioModeBtn?.classList.remove("active");
    if (elements.liveModeSettingsBtn) elements.liveModeSettingsBtn.textContent = "Démarrer";
}

function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, char => ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"}[char]));
}

function formatAssistantMessage(value) {
    const source = escapeHtml(value).replace(/\r\n?/g, "\n");
    const blocks = source.split(/```([\w-]*)\n([\s\S]*?)```/g);
    let html = "";
    for (let i = 0; i < blocks.length; i++) {
        if (i % 3 === 1) {
            const code = blocks[i + 1] || "";
            html += `<pre class="message-code"><code>${code}</code></pre>`;
            i += 2;
            continue;
        }
        let part = blocks[i];
        part = part.replace(/^### (.+)$/gm, "<h4>$1</h4>").replace(/^## (.+)$/gm, "<h3>$1</h3>").replace(/^# (.+)$/gm, "<h2>$1</h2>");
        part = part.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>").replace(/(^|[^*])\*(?!\s)(.+?)\*(?!\*)/g, "$1<em>$2</em>").replace(/`([^`]+)`/g, "<code>$1</code>");
        const lines = part.split("\n");
        let listType = null;
        let paragraph = [];
        const flushParagraph = () => { if (paragraph.length) { html += `<p>${paragraph.join("<br>")}</p>`; paragraph = []; } };
        const closeList = () => { if (listType) { html += listType === "ol" ? "</ol>" : "</ul>"; listType = null; } };
        for (let n = 0; n < lines.length; n++) {
            const line = lines[n];
            const unordered = line.match(/^\s*[-*]\s+(.+)$/);
            const ordered = line.match(/^\s*\d+[.)]\s+(.+)$/);
            const isTable = line.includes("|") && n + 1 < lines.length && /^\s*\|?\s*:?-{3,}/.test(lines[n + 1]);
            if (isTable) {
                flushParagraph(); closeList();
                const cells = value => value.trim().replace(/^\||\|$/g, "").split("|").map(cell => cell.trim());
                const headers = cells(line); n++;
                html += "<div class=\"message-table-wrap\"><table class=\"message-table\"><thead><tr>" + headers.map(cell => `<th>${cell}</th>`).join("") + "</tr></thead><tbody>";
                while (n + 1 < lines.length && lines[n + 1].includes("|")) { n++; const row = cells(lines[n]); html += "<tr>" + headers.map((_, index) => `<td>${row[index] || ""}</td>`).join("") + "</tr>"; }
                html += "</tbody></table></div>";
            } else if (unordered || ordered) {
                flushParagraph(); const nextType = ordered ? "ol" : "ul";
                if (listType !== nextType) { closeList(); html += nextType === "ol" ? "<ol>" : "<ul>"; listType = nextType; }
                html += `<li>${(ordered || unordered)[1]}</li>`;
            } else { closeList(); if (!line.trim()) flushParagraph(); else paragraph.push(line); }
        }
        flushParagraph(); closeList();
    }
    return html || "<p></p>";
}

function initializeVoiceRecognition() {
    elements.voiceBtn?.addEventListener("click", toggleVoiceRecording);
}

async function toggleVoiceRecording() {
    if (state.mediaRecorder && state.mediaRecorder.state === "recording") {
        state.mediaRecorder.stop();
        return;
    }

    // Mode dictée de secours pour les navigateurs sans MediaRecorder.
    if (state.recognition && state.voiceActive && !state.mediaRecorder) {
        const transcript = await finishVoiceSpeechRecognition();
        state.voiceActive = false;
        elements.voiceBtn?.classList.remove("recording");
        elements.voiceBtn?.setAttribute("aria-label", "Enregistrer un message vocal");
        elements.voiceBtn?.setAttribute("title", "Enregistrer un message vocal");
        if (transcript) {
            if (elements.messageInput) elements.messageInput.value = "";
            await sendMessage(transcript);
        } else {
            showNotification("Aucune parole n'a été reconnue. Réessayez.", "error");
        }
        return;
    }

    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
        initializeSpeechRecognitionFallback();
        return;
    }

    try {
        state.discardRecording = false;
        state.voiceStream = await navigator.mediaDevices.getUserMedia({
            audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true }
        });
        state.audioChunks = [];

        const preferred = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4"];
        const mimeType = preferred.find(type => MediaRecorder.isTypeSupported(type));
        state.mediaRecorder = new MediaRecorder(
            state.voiceStream,
            mimeType ? { mimeType } : undefined
        );

        state.mediaRecorder.ondataavailable = event => {
            if (event.data?.size) state.audioChunks.push(event.data);
        };

        state.mediaRecorder.onerror = event => {
            console.error("MEDIA RECORDER ERROR:", event.error);
            showNotification("L'enregistrement vocal a rencontré une erreur.", "error");
            cleanupVoiceStream();
        };

        state.mediaRecorder.onstop = async () => {
            const blob = new Blob(state.audioChunks, {
                type: state.mediaRecorder?.mimeType || "audio/webm"
            });
            const discard = state.discardRecording;
            const transcript = await finishVoiceSpeechRecognition();
            cleanupVoiceStream();
            state.discardRecording = false;
            if (discard) return;

            // Priorité à la transcription : STEM reçoit du texte plutôt qu'un fichier audio.
            if (transcript.trim()) {
                if (elements.messageInput) elements.messageInput.value = "";
                showNotification("Voix convertie en texte. Envoi à STEM…");
                await sendMessage(transcript.trim());
                return;
            }

            // Repli compatible : si la reconnaissance vocale du navigateur n'est pas
            // disponible ou n'a rien reconnu, conserver l'envoi audio existant.
            if (!blob.size) {
                showNotification("Aucune parole n'a été reconnue. Réessayez en parlant plus près du microphone.", "error");
                return;
            }
            const extension = blob.type.includes("mp4") ? "m4a" : "webm";
            const audioFile = new File([blob], `message-vocal.${extension}`, { type: blob.type });
            state.selectedFile = audioFile;
            if (elements.messageInput && !elements.messageInput.value.trim()) {
                elements.messageInput.value = "Transcris cet enregistrement, résume son contenu et réponds aux éventuelles questions qu'il contient.";
            }
            renderAttachmentPreview();
            showNotification("Transcription du navigateur indisponible : envoi de l'audio pour analyse.");
            await sendMessage();
        };

        startVoiceSpeechRecognition();
        state.mediaRecorder.start(250);
        state.voiceActive = true;
        elements.voiceBtn?.classList.add("recording");
        elements.voiceBtn?.setAttribute("aria-label", "Arrêter l'enregistrement vocal");
        elements.voiceBtn?.setAttribute("title", "Arrêter l'enregistrement");
        showNotification("Enregistrement en cours. Appuyez de nouveau pour terminer.");
    } catch (error) {
        console.error("VOICE START ERROR:", error);
        showNotification(
            error.name === "NotAllowedError"
                ? "Autorisez l'accès au microphone pour enregistrer votre voix."
                : "Impossible de démarrer le microphone. Vérifiez la connexion sécurisée et les permissions.",
            "error"
        );
        cleanupVoiceStream();
    }
}

function startVoiceSpeechRecognition() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    state.voiceTranscript = "";
    state.voiceInterim = "";
    state.voiceRecognitionFailed = false;
    if (!SpeechRecognition) return false;

    try {
        const recognition = new SpeechRecognition();
        recognition.lang = elements.languageSelect?.value || "fr-FR";
        recognition.continuous = true;
        recognition.interimResults = true;
        recognition.maxAlternatives = 1;
        recognition.onresult = event => {
            let interim = "";
            for (let i = event.resultIndex; i < event.results.length; i++) {
                const result = event.results[i];
                const text = result?.[0]?.transcript || "";
                if (result.isFinal && text.trim()) state.voiceTranscript += `${text.trim()} `;
                else if (!result.isFinal) interim += text;
            }
            state.voiceInterim = interim;
            if (elements.messageInput) {
                elements.messageInput.value = `${state.voiceTranscript}${state.voiceInterim}`.trim();
                autoResizeTextarea();
            }
        };
        recognition.onerror = event => {
            if (event.error !== "aborted" && event.error !== "no-speech") {
                state.voiceRecognitionFailed = true;
                console.warn("VOICE TRANSCRIPTION ERROR:", event.error);
            }
        };
        recognition.onend = () => { state.voiceRecognitionEnded = true; };
        state.recognition = recognition;
        state.voiceRecognitionEnded = false;
        recognition.start();
        return true;
    } catch (error) {
        state.voiceRecognitionFailed = true;
        state.recognition = null;
        console.warn("VOICE TRANSCRIPTION START ERROR:", error);
        return false;
    }
}

async function finishVoiceSpeechRecognition() {
    const recognition = state.recognition;
    if (recognition) {
        try { recognition.stop(); } catch (error) {
            console.warn("VOICE TRANSCRIPTION STOP ERROR:", error);
        }
        // L'API Web Speech peut livrer son dernier résultat juste après stop().
        const startedAt = Date.now();
        while (!state.voiceRecognitionEnded && Date.now() - startedAt < 1800) {
            await new Promise(resolve => window.setTimeout(resolve, 50));
        }
    }
    const transcript = String(state.voiceTranscript || "").trim();
    state.recognition = null;
    state.voiceInterim = "";
    return transcript;
}

function initializeSpeechRecognitionFallback() {
    const supported = startVoiceSpeechRecognition();
    if (!supported) {
        showNotification("La reconnaissance vocale n'est pas disponible dans ce navigateur. Essayez Chrome à jour.", "error");
        return;
    }
    state.voiceActive = true;
    elements.voiceBtn?.classList.add("recording");
    elements.voiceBtn?.setAttribute("aria-label", "Arrêter la dictée vocale");
    elements.voiceBtn?.setAttribute("title", "Arrêter la dictée vocale");
    showNotification("Parlez : votre voix sera convertie en texte.");
}

function cleanupVoiceStream() {
    state.voiceActive = false;
    state.voiceStream?.getTracks().forEach(track => track.stop());
    state.voiceStream = null;
    state.mediaRecorder = null;
    state.audioChunks = [];
    elements.voiceTranscript = "";
    state.voiceInterim = "";
    elements.voiceBtn?.classList.remove("recording");
    elements.voiceBtn?.setAttribute("aria-label", "Enregistrer un message vocal");
    elements.voiceBtn?.setAttribute("title", "Enregistrer un message vocal");
}

function stopVoiceRecognition() {
    const wasRecording = state.mediaRecorder?.state === "recording";
    if (wasRecording) {
        state.discardRecording = true;
        try { state.mediaRecorder.stop(); } catch (error) { console.warn("RECORDER CANCEL ERROR:", error); }
    }
    if (state.recognition && state.voiceActive) {
        try { state.recognition.stop(); } catch (error) { console.warn("VOICE STOP ERROR:", error); }
    }
    if (!wasRecording) cleanupVoiceStream();
    state.voiceActive = false;
    elements.voiceBtn?.classList.remove("recording");
}

function getFileMimeType(file) {
    let mime = String(file?.type || "").toLowerCase().split(";")[0].trim();
    const extension = String(file?.name || "").toLowerCase().split(".").pop();
    const extensionMime = {
        jpg:"image/jpeg",jpeg:"image/jpeg",png:"image/png",webp:"image/webp",heic:"image/heic",heif:"image/heif",
        pdf:"application/pdf",txt:"text/plain",md:"text/markdown",json:"application/json",csv:"text/csv",
        docx:"application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        xlsx:"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        pptx:"application/vnd.openxmlformats-officedocument.presentationml.presentation",
        webm:"audio/webm",ogg:"audio/ogg",opus:"audio/ogg",m4a:"audio/mp4",mp3:"audio/mpeg",wav:"audio/wav",aac:"audio/aac",flac:"audio/flac",
        mp4:"video/mp4",mov:"video/quicktime"
    };
    if ((!mime || mime === "application/octet-stream" || !Object.values(extensionMime).includes(mime)) && extensionMime[extension]) {
        mime = extensionMime[extension];
    }
    if (mime === "image/jpg") mime = "image/jpeg";
    return mime || "application/octet-stream";
}

function formatFileSize(bytes) {
    const size = Number(bytes || 0);
    if (size < 1024) return `${size} o`;
    if (size < 1024 * 1024) return `${(size / 1024).toFixed(0)} Ko`;
    return `${(size / 1024 / 1024).toFixed(2)} Mo`;
}

function selectAttachment(file) {
    const mime = getFileMimeType(file);
    const allowed = [
        "application/pdf", "text/plain", "text/markdown", "application/json", "text/csv",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        "image/jpeg", "image/png", "image/webp", "image/heic", "image/heif",
        "audio/webm", "audio/ogg", "audio/mp4", "audio/mpeg", "audio/mp3", "audio/wav", "audio/x-wav", "audio/aac", "audio/flac",
        "video/mp4", "video/mpeg", "video/mov", "video/quicktime", "video/webm"
    ];
    if (!allowed.includes(mime)) {
        showNotification("Format non pris en charge. Utilisez une image, PDF, DOCX, XLSX, PPTX, TXT, CSV, audio ou vidéo.", "error");
        return;
    }
    if (file.size > 15 * 1024 * 1024) {
        showNotification("Le fichier dépasse la limite de 15 Mo.", "error");
        return;
    }
    state.selectedFile = file;
    renderAttachmentPreview();
}

function renderAttachmentPreview() {
    const host = elements.attachmentPreview;
    if (!host) return;
    host.replaceChildren();
    if (!state.selectedFile) {
        host.hidden = true;
        return;
    }
    host.hidden = false;
    const file = state.selectedFile;
    const mime = getFileMimeType(file);
    host.classList.add("attachment-preview-card");

    if (mime.startsWith("image/") && window.URL?.createObjectURL) {
        const image = document.createElement("img");
        image.className = "attachment-preview-image";
        image.alt = "Aperçu de l'image à envoyer";
        image.src = URL.createObjectURL(file);
        image.addEventListener("error", () => image.remove(), { once: true });
        host.appendChild(image);
    } else {
        const icon = document.createElement("span");
        icon.className = "attachment-preview-icon";
        icon.textContent = mime === "application/pdf" ? "PDF" : mime.includes("wordprocessing") ? "DOC" : mime.includes("spreadsheet") || mime === "text/csv" ? "XLS" : mime.includes("presentation") ? "PPT" : mime.startsWith("audio/") ? "♫" : mime.startsWith("video/") ? "▶" : "▤";
        host.appendChild(icon);
    }

    const details = document.createElement("span");
    details.className = "attachment-preview-details";
    const name = document.createElement("strong");
    name.textContent = file.name || "Fichier joint";
    const meta = document.createElement("small");
    meta.textContent = `${mime.startsWith("image/") ? "Image" : mime === "application/pdf" ? "Document PDF" : "Document"} · ${formatFileSize(file.size)}`;
    details.append(name, meta);

    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "attachment-remove";
    remove.textContent = "×";
    remove.setAttribute("aria-label", "Retirer le fichier");
    remove.addEventListener("click", () => {
        state.selectedFile = null;
        renderAttachmentPreview();
    });
    host.append(details, remove);
}


/* ==========================================================
   16. CLAVIER
   ========================================================== */

function initializeKeyboard() {
    const updateViewport = () => {
        const viewport = window.visualViewport;
        const height = viewport ? viewport.height : window.innerHeight;
        document.documentElement.style.setProperty("--stem-viewport-height", `${Math.max(240, height)}px`);
        document.documentElement.style.setProperty("--stem-keyboard-offset", `${Math.max(0, window.innerHeight - height - (viewport ? viewport.offsetTop : 0))}px`);
    };
    updateViewport();
    window.addEventListener("resize", updateViewport, { passive: true });
    window.visualViewport?.addEventListener("resize", updateViewport, { passive: true });
    window.visualViewport?.addEventListener("scroll", updateViewport, { passive: true });

    elements.messageInput?.addEventListener("focus", () => {
        updateViewport();
        // Le champ reste visible sans déplacer tout l'historique hors écran.
        requestAnimationFrame(() => elements.messageInput?.scrollIntoView({ block: "nearest", behavior: "smooth" }));
    });
    elements.messageInput?.addEventListener("keydown", event => {
        if (event.key === "Enter" && !event.shiftKey) {
            event.preventDefault();
            sendMessage();
        }
    });
}


/* ==========================================================
   17. NOTIFICATIONS
   ========================================================== */

function showNotification(
    message,
    type = "success"
) {

    const notification = document.createElement("div");

    notification.className = "stem-notification";
    notification.textContent = message;

    notification.style.cssText = `
        position: fixed;
        top: 75px;
        right: 20px;
        z-index: 1000;
        max-width: 320px;
        padding: 13px 17px;
        border-radius: 10px;
        background: ${type === "error" ? "#572535" : "#303030"};
        border: 1px solid ${type === "error" ? "#a74760" : "#454545"};
        color: white;
        font-size: 13px;
        line-height: 1.5;
        box-shadow: 0 5px 20px rgba(0,0,0,.2);
    `;

    document.body.appendChild(notification);

    window.setTimeout(() => {
        notification.remove();
    }, 3500);
}


/* ==========================================================
   18. CONNEXION À LA PLATEFORME
   ========================================================== */

function setConnectionStatus(connected) {

    state.connection = Boolean(connected);

    console.log(
        state.connection
            ? "STEM : connexion disponible."
            : "STEM : connexion indisponible."
    );
}


async function checkConnection() {

    try {

        const response = await fetch(
            STEM_CONFIG.infoEndpoint,
            {
                method: "GET",

                headers: {
                    "Accept": "application/json"
                },

                credentials: "same-origin"
            }
        );

        setConnectionStatus(response.ok);

    } catch (error) {

        setConnectionStatus(false);
    }
}


/* ==========================================================
   19. API JAVASCRIPT PUBLIQUE
   ========================================================== */

window.STEM_AI = {

    newConversation,

    sendMessage,

    showNotification,

    setConnectionStatus,

    getVersion() {
        return STEM_CONFIG.version;
    },

    getConversationId() {
        return state.conversationId;
    },

    getMessages() {
        return state.messages.map(item => ({ ...item }));
    },

    getConversations() {
        return state.conversations.map(item => ({
            ...item,
            messages: item.messages.map(message => ({
                ...message
            }))
        }));
    }
};
