// Fade-in effect
window.onload = () => {
  const splash = document.getElementById("splash");
  const splashText = document.getElementById("splash-text");

  // Show text with fade-in
  splashText.style.opacity = "1";

  // After 2s, fade out splash
  setTimeout(() => {
    splash.style.opacity = "0";
    setTimeout(() => {
      splash.style.display = "none";
      document.getElementById("login").style.display = "flex";
    }, 1000); // match fade-out duration
  }, 2000); // delay before hiding
};


// WebSocket setup
let socket;
let username;
let room;

function enterRoom() {
  username = document.getElementById("username").value;
  room = document.getElementById("room").value;
  if (!username || !room) {
    alert("Enter username and room!");
    return;
  }
  document.getElementById("login").style.display = "none";
  document.getElementById("main").style.display = "flex";

  socket = new WebSocket("ws://localhost:2024");

  socket.onopen = () => {
    socket.send(JSON.stringify({action: "login", username: username}));
    socket.send(JSON.stringify({action: "join", room: room}));
  };

  socket.onmessage = (event) => {
    const data = JSON.parse(event.data);
    const chatBox = document.getElementById("chat-box");

    if (data.type === "chat") {
      const msg = document.createElement("p");
      msg.className = "message " + (data.sender === username ? "me" : "other");
      msg.textContent = `${data.sender}: ${data.message}`;
      chatBox.appendChild(msg);
    } else if (data.type === "system") {
      const sys = document.createElement("p");
      sys.id = "system";
      sys.textContent = `[SYSTEM] ${data.message}`;
      chatBox.appendChild(sys);
    } else if (data.type === "history") {
      const hist = document.createElement("p");
      hist.id = "system";
      hist.textContent = "--- Last 5 Messages ---";
      chatBox.appendChild(hist);
      data.messages.forEach(m => {
        const msg = document.createElement("p");
        msg.textContent = `${m.sender}: ${m.message}`;
        chatBox.appendChild(msg);
      });
    } else if (data.type === "members") {
      const countEl = document.getElementById("member-count");
      const listEl = document.getElementById("member-list");
      countEl.textContent = `Members: ${data.count}`;
      listEl.innerHTML = "";
      data.users.forEach(user => {
        const li = document.createElement("li");
        li.textContent = user;
        listEl.appendChild(li);
      });
    } else if (data.type === "error") {
      alert(data.message);
    }

    chatBox.scrollTop = chatBox.scrollHeight;
  };
}

function sendMessage() {
  const msgInput = document.getElementById("message");
  const message = msgInput.value;
  if (message && socket) {
    socket.send(JSON.stringify({action: "message", room: room, message: message}));
    msgInput.value = "";
  }
}

function logout() {
  if (socket) {
    socket.close();
    socket = null;
  }
  username = null;
  room = null;

  // Reset UI
  document.getElementById("main").style.display = "none";
  document.getElementById("login").style.display = "flex";
  document.getElementById("chat-box").innerHTML = "";
  document.getElementById("member-count").textContent = "Members: 0";
  document.getElementById("member-list").innerHTML = "";
}
