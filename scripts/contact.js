// Сохраняем выбор врача при переходе из карточки на страницу контактов.
const doctors = {
    mukhinvv: "Мухин Вячеслав Викторович",
    kiselevaav: "Киселева Алина Владимировна",
    semaginaia: "Семагина Ирина Алексеевна",
    shishkinasv: "Шишкина Светлана Викторовна",
    chukarinasa: "Чукарина Светлана Александровна",
    baevaaa: "Баева Анна Александровна",
    vorobjovagv: "Воробьёва Галина Валерьевна",
    zvezdinayud: "Звездина Юлия Дмитриевна",
};

const doctorId = new URLSearchParams(window.location.search).get("doctor");
const doctorName = Object.hasOwn(doctors, doctorId) ? doctors[doctorId] : null;

if (doctorName) {
    const notice = document.getElementById("selected-doctor");
    const emailLink = document.getElementById("booking-email");
    const subject = encodeURIComponent(`Запись к врачу — ${doctorName}`);
    const body = encodeURIComponent(`Здравствуйте! Хочу записаться к врачу ${doctorName}.`);

    notice.textContent = `Вы выбрали врача: ${doctorName}. Назовите его администратору при звонке.`;
    notice.hidden = false;
    emailLink.href = `mailto:info@stomatologiya-apelsin.ru?subject=${subject}&body=${body}`;
}

for (const button of document.querySelectorAll("[data-copy-phone]")) {
    if (!navigator.clipboard?.writeText) continue;
    const phone = button.parentElement.querySelector('a[href^="tel:"]').textContent.trim();
    const status = button.closest(".contact-primary").querySelector(".copy-phone-status");
    button.hidden = false;
    button.addEventListener("click", async () => {
        try {
            await navigator.clipboard.writeText(phone);
            status.textContent = "Номер скопирован";
        } catch {
            status.textContent = "Не удалось скопировать номер.";
        }
    });
}

const mapDisclosure = document.querySelector(".map-disclosure");
if (mapDisclosure) {
    const embed = mapDisclosure.querySelector("[data-map-embed]");
    mapDisclosure.hidden = false;
    mapDisclosure.addEventListener("toggle", () => {
        if (!mapDisclosure.open || !embed.isConnected) return;
        embed.replaceWith(embed.content.cloneNode(true));
    });
}
