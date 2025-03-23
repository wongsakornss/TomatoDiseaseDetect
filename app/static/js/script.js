$(document).ready(function () {
    function fetchNotifications() {
        axios.get('/api/get_notify')
            .then(function (response) {
                const data = response.data;
                if (data.status === "success") {
                    const notifications = data.notifications;
                    $('#notificationsContainer').empty();
                    $('#notificationCount').text(notifications.length);
                    if (notifications.length === 0) {
                        $('#notificationsContainer').append('<span class="text-muted">ไม่มีการแจ้งเตือนใหม่</span>');
                    } else {
                        notifications.forEach(notification => {
                            const item = `
                                <div class="notification-item" id="notification-${notification.id}">
                                    <p>${notification.inspection_date}</p>
                                    <p><strong>${notification.subject}</strong> (ฟาร์ม: ${notification.farm_id})</p>
                                    <p>${notification.message}</p>
                                    <div class="mt-2">
                                        ${getActionButtons(notification)}
                                    </div>
                                </div>
                                <hr>`;
                            $('#notificationsContainer').append(item);
                        });
                    }
                } else {
                    console.error("Error:", data.message);
                }
                })
                .catch(function (error) {
                    console.error("Error fetching notifications:", error);
                });
        }

        function getActionButtons(notification) {
            if (notification.subject === 'ข้อความจากเจ้าหน้าที่') {
                return '';
            }
            if (notification.status === 'กำลังดำเนินการ' || notification.status === 'เสร็จสิ้น') {
                return `<p class="text-success">คุณได้ยินยอมให้เจ้าหน้าที่เก็บตัวอย่างดินในสวนของท่าน</p>`;
            } else if (notification.status === 'ไม่ยินยอม') {
                return `<p class="text-danger">คุณไม่ยินยอมให้เจ้าหน้าที่เก็บตัวอย่างดินในสวนของท่าน</p>`;
            } else {
                return `
                    <button class="btn btn-success btn-sm" onclick="respondNotification(${notification.id}, 'ยินยอม')">ยินยอม</button>
                    <button class="btn btn-danger btn-sm" onclick="respondNotification(${notification.id}, 'ปฏิเสธ')">ปฏิเสธ</button>
                `;
            }
        }

        window.respondNotification = function (notificationId, response) {
            let status;
            
            // กำหนดสถานะตามปุ่มที่กด
            if (response === 'ยินยอม') {
                status = 'กำลังดำเนินการ';  // ตั้งสถานะเป็น 'กำลังดำเนินการ' เมื่อกดยินยอม
            } else if (response === 'ปฏิเสธ') {
                status = 'ไม่ยินยอม';  // ตั้งสถานะเป็น 'ไม่ยินยอม' เมื่อกดปฏิเสธ
            }

            axios.post(`/api/update_status/${notificationId}`, { status })
                .then(function (response) {
                    const data = response.data;
                    if (data.status === "success") {
                        let message;
                        if (status === 'กำลังดำเนินการ' || status === 'เสร็จสิ้น') {
                            message = `<p class="text-success">คุณได้ยินยอมให้เจ้าหน้าที่เก็บตัวอย่างดินในสวนของท่าน</p>`;
                        } else if (status === 'ไม่ยินยอม') {
                            message = `<p class="text-danger">คุณไม่ยินยอมให้เจ้าหน้าที่เก็บตัวอย่างดินในสวนของท่าน</p>`;
                        }

                        else {
                            message = `<p class="text-success">คุณได้ยินยอมให้เจ้าหน้าที่เก็บตัวอย่างดินในสวนของท่าน</p>`;
                        }

                        // อัปเดตข้อความ
                        $(`#notification-${notificationId} .mt-2`).html(message);

                        // ซ่อนปุ่ม "ยินยอม" และ "ปฏิเสธ" หลังจากการยืนยัน
                        $(`#notification-${notificationId} .btn`).hide();

                        // Toast notification
                        showToast("อัปเดตสถานะสำเร็จ", "success");
                    } else {
                        showToast(`Error: ${data.message}`, "error");
                    }
                })
                .catch(function (error) {
                    showToast("เกิดข้อผิดพลาดระหว่างการอัปเดต", "error");
                    console.error("Error updating status:", error);
                });
        };



        function showToast(message, type) {
            const toast = $(`<div class="toast ${type}">${message}</div>`);
            $("body").append(toast);
            toast.fadeIn(400).delay(3000).fadeOut(400, function () {
                $(this).remove();
            });
        }

        fetchNotifications();
    });

    document.addEventListener("DOMContentLoaded", function() {
        const currentPath = window.location.pathname;
        const homeLink = document.getElementById('home-link');

        if (currentPath === '/') {
            homeLink.classList.add('active');
        }
    });