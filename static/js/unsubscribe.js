document.addEventListener("DOMContentLoaded" , async () => {
    await delay(5000);
    window.location.replace("/register");
})


const delay = ms => new Promise(res => setTimeout(res, ms));