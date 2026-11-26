document.addEventListener('DOMContentLoaded', () => {
    const video = document.getElementById('zoom-video');
    const xpUI = document.getElementById('xp-ui');
    const scrollContainer = document.querySelector('.scroll-container');

    // Attempt to preload/ready the video
    if (video) {
        video.pause();
        // Force load for better seeking performance
        video.load();
        const videoWrapper = document.getElementById('video-wrapper');
        
        window.addEventListener('scroll', () => {
            const scrollMax = scrollContainer.getBoundingClientRect().height - window.innerHeight;
            let progress = window.scrollY / scrollMax;
            
            if (progress < 0) progress = 0;
            if (progress > 1) progress = 1;

            if (video.duration) {
                video.currentTime = video.duration * progress;
            }

            // At the very end of the scroll, make the UI interactive
            if (progress >= 0.99) {
                xpUI.classList.add('interactive');
            } else {
                xpUI.classList.remove('interactive');
            }
        });
    }

    const desktop = document.getElementById('desktop');
    const startBtn = document.getElementById('start-btn');
    const startMenu = document.getElementById('start-menu');
    const taskbarTasks = document.getElementById('taskbar-tasks');

    // Toggle Start Menu
    startBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        const isVisible = startMenu.style.display === 'flex';
        startMenu.style.display = isVisible ? 'none' : 'flex';
        if (!isVisible) {
            startBtn.classList.add('active');
        } else {
            startBtn.classList.remove('active');
        }
    });

    // Close Start Menu on outside click
    document.addEventListener('click', (e) => {
        if (!startMenu.contains(e.target) && !startBtn.contains(e.target)) {
            startMenu.style.display = 'none';
            startBtn.classList.remove('active');
        }
    });

    // Handle Desktop Icons (Single click select, Double click open)
    const icons = document.querySelectorAll('.desktop-icon, .start-menu-item');
    icons.forEach(icon => {
        icon.addEventListener('click', (e) => {
            e.stopPropagation();
            // Deselect all
            document.querySelectorAll('.desktop-icon').forEach(i => i.classList.remove('selected'));
            if(icon.classList.contains('desktop-icon')) {
                icon.classList.add('selected');
            }
        });

        icon.addEventListener('dblclick', () => {
            openWindow(icon.getAttribute('data-window'));
            if(icon.classList.contains('start-menu-item')) {
                startMenu.style.display = 'none';
                startBtn.classList.remove('active');
            }
        });
        
        // Make start menu items open on single click too
        if(icon.classList.contains('start-menu-item')) {
            icon.addEventListener('click', () => {
                openWindow(icon.getAttribute('data-window'));
                startMenu.style.display = 'none';
                startBtn.classList.remove('active');
            });
        }
    });

    // Deselect desktop icons when clicking empty desktop space
    desktop.addEventListener('click', () => {
        document.querySelectorAll('.desktop-icon').forEach(i => i.classList.remove('selected'));
    });

    let zIndexCounter = 100;
    const openWindows = new Set();

    function openWindow(windowId) {
        if (!windowId) return;
        
        const win = document.getElementById(windowId);
        if (!win) return;

        win.style.display = 'block';
        bringToFront(win);
        
        if (!openWindows.has(windowId)) {
            openWindows.add(windowId);
            createTaskbarItem(windowId, win.querySelector('.title-bar-text').textContent);
        }
    }

    function closeWindow(windowId) {
        const win = document.getElementById(windowId);
        if (win) {
            win.style.display = 'none';
            openWindows.delete(windowId);
            const taskItem = document.querySelector(`.task-btn[data-window="${windowId}"]`);
            if (taskItem) taskItem.remove();
        }
    }

    function bringToFront(win) {
        zIndexCounter++;
        win.style.zIndex = zIndexCounter;
        
        // Update taskbar active state
        document.querySelectorAll('.task-btn').forEach(btn => btn.classList.remove('active'));
        const taskBtn = document.querySelector(`.task-btn[data-window="${win.id}"]`);
        if(taskBtn) taskBtn.classList.add('active');
    }

    function createTaskbarItem(windowId, title) {
        const btn = document.createElement('div');
        btn.className = 'task-btn active';
        btn.setAttribute('data-window', windowId);
        
        // Assign correct icon based on window ID
        let iconSrc = 'https://win98icons.alexmeub.com/icons/png/directory_open_file_mydocs-4.png';
        if(windowId === 'about-window') iconSrc = 'https://win98icons.alexmeub.com/icons/png/user_computer-0.png';
        if(windowId === 'skills-window') iconSrc = 'https://win98icons.alexmeub.com/icons/png/network_cool_two_pcs-0.png';
        if(windowId === 'services-window') iconSrc = 'https://win98icons.alexmeub.com/icons/png/gears-0.png';
        if(windowId === 'contact-window') iconSrc = 'https://win98icons.alexmeub.com/icons/png/msn2-1.png';

        btn.innerHTML = `<img src="${iconSrc}" alt=""> <span>${title}</span>`;
        
        btn.addEventListener('click', () => {
            const win = document.getElementById(windowId);
            if (win.style.display === 'none') {
                win.style.display = 'block';
                bringToFront(win);
            } else {
                if (win.style.zIndex == zIndexCounter) {
                    win.style.display = 'none';
                    btn.classList.remove('active');
                } else {
                    bringToFront(win);
                }
            }
        });
        
        taskbarTasks.appendChild(btn);
    }

    // Draggable Windows
    const windows = document.querySelectorAll('.window');
    windows.forEach(win => {
        const titleBar = win.querySelector('.title-bar');
        const closeBtn = win.querySelector('.close-btn');
        
        win.addEventListener('mousedown', () => bringToFront(win));
        
        closeBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            closeWindow(win.id);
        });
        
        let isDragging = false;
        let startX, startY, initialX, initialY;

        titleBar.addEventListener('mousedown', (e) => {
            if (e.target.tagName === 'BUTTON') return;
            isDragging = true;
            startX = e.clientX;
            startY = e.clientY;
            initialX = win.offsetLeft;
            initialY = win.offsetTop;
            bringToFront(win);
        });

        document.addEventListener('mousemove', (e) => {
            if (!isDragging) return;
            const dx = e.clientX - startX;
            const dy = e.clientY - startY;
            win.style.left = `${initialX + dx}px`;
            win.style.top = `${initialY + dy}px`;
        });

        document.addEventListener('mouseup', () => {
            isDragging = false;
        });
    });
});
