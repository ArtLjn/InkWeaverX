   // API 基础地址
        const API_BASE_URL = 'http://localhost:8000';

        let books = [];
        let currentSelectedBook = null;
        let chapters = [];
        let playbackStatus = {};
        let countdownInterval = null;  // 倒计时定时器
        let lastPosition = null;  // 最后听书位置
        let confirmCallback = null;  // 确认模态框回调函数

        // 初始化
        async function init() {
            await loadBooks();
            setInterval(updateStatus, 2000);
            setInterval(updateCountdownStatus, 1000);  // 每秒更新倒计时
            setInterval(loadHistory, 5000);  // 每5秒更新历史记录
        }
        
        // 加载书籍列表
        async function loadBooks() {
            try {
                const response = await fetch(`${API_BASE_URL}/api/books`);
                books = await response.json();
                renderBooks();

                // 如果有书籍，默认选中第一个
                if (books.length > 0 && !currentSelectedBook) {
                    selectBook(books[0].name);
                }
            } catch (error) {
                console.error('加载书籍失败:', error);
            }
        }

        // 渲染书籍列表
        function renderBooks() {
            const container = document.getElementById('bookList');

            if (books.length === 0) {
                container.innerHTML = '<div class="empty-state">暂无书籍<br>点击上方按钮创建新书</div>';
                return;
            }

            container.innerHTML = books.map(book => `
                <div class="book-item ${book.name === currentSelectedBook ? 'selected' : ''}" 
                     onclick="selectBook('${book.name}')">
                    <div class="book-title">📖 ${book.name}</div>
                    <div class="book-meta">
                        ${book.theme}<br>
                        已生成 ${book.generated_chapters}/${book.chapter_count} 章
                    </div>
                </div>
            `).join('');
        }

        // 选择书籍
        async function selectBook(bookName) {
            try {
                await fetch(`${API_BASE_URL}/api/books/${bookName}/select`, { method: 'POST' });
                currentSelectedBook = bookName;

                // 更新UI
                document.getElementById('currentBook').textContent = bookName;
                renderBooks();

                // 加载书籍详情和章节
                await loadBookDetail(bookName);
                await loadChapters(bookName);
                
                // 加载书籍统计和最后位置
                await loadBookStatistics(bookName);
                await loadLastPosition(bookName);
            } catch (error) {
                console.error('选择书籍失败:', error);
            }
        }

        // 加载书籍详情
        async function loadBookDetail(bookName) {
            try {
                const response = await fetch(`${API_BASE_URL}/api/books/${bookName}`);
                const book = await response.json();

                const infoDiv = document.getElementById('bookInfo');
                infoDiv.style.display = 'block';
                infoDiv.innerHTML = `
                    <div class="stat-row">
                        <span>📚 书名：</span>
                        <span>${book.name}</span>
                    </div>
                    <div class="stat-row">
                        <span>🎭 主题：</span>
                        <span>${book.theme}</span>
                    </div>
                    <div class="stat-row">
                        <span>📖 章节数：</span>
                        <span>${book.chapter_count} 章</span>
                    </div>
                `;
            } catch (error) {
                console.error('加载书籍详情失败:', error);
            }
        }

        // 加载章节列表
        async function loadChapters(bookName) {
            try {
                const response = await fetch(`${API_BASE_URL}/api/books/${bookName}/chapters`);
                const data = await response.json();
                chapters = data.chapters;
                renderChapters();
            } catch (error) {
                console.error('加载章节失败:', error);
            }
        }

        // 渲染章节列表
        function renderChapters() {
            const container = document.getElementById('chapterList');
            const generateAllBtn = document.getElementById('generateAllBtn');

            if (!currentSelectedBook) {
                container.innerHTML = '<div class="empty-state">请先选择一本书</div>';
                generateAllBtn.style.display = 'none';
                return;
            }

            if (chapters.length === 0) {
                container.innerHTML = '<div class="empty-state">暂无章节</div>';
                generateAllBtn.style.display = 'none';
                return;
            }

            // 检查是否有未生成的章节
            const unfinishedChapters = chapters.filter(ch => !ch.is_generated);
            if (unfinishedChapters.length > 0) {
                generateAllBtn.style.display = 'inline-block';
                generateAllBtn.textContent = `⚡ 一键生成未生成章节 (${unfinishedChapters.length})`;
            } else {
                generateAllBtn.style.display = 'none';
            }

            container.innerHTML = chapters.map(chapter => {
                const isGenerated = chapter.is_generated;
                const isPlaying = playbackStatus.current_chapter === chapter.index;

                let statusClass = '';
                let statusText = '';

                if (isPlaying) {
                    statusClass = 'playing';
                    statusText = '🎵 正在播放';
                } else if (isGenerated) {
                    statusClass = 'generated';
                    statusText = `✅ 已生成 (${chapter.word_count}字/${chapter.target_length}字)`;
                } else {
                    statusText = `⚪️ 未生成 (目标${chapter.target_length}字)`;
                }

                return `
                    <div class="chapter-item ${statusClass}">
                        <div class="chapter-info">
                            <div class="chapter-title">${chapter.title}</div>
                            <div class="chapter-status">${statusText}</div>
                        </div>
                        <div class="chapter-actions">
                            ${!isGenerated ? `
                                <button class="btn btn-warning btn-small" onclick="generateChapter(${chapter.index})">
                                    生成
                                </button>
                            ` : `
                                <button class="btn btn-primary btn-small" onclick="readChapter(${chapter.index})" ${playbackStatus.is_playing ? 'disabled' : ''}>
                                    播放
                                </button>
                                <button class="btn btn-success btn-small" onclick="viewContent(${chapter.index})">
                                    预览
                                </button>
                            `}
                        </div>
                    </div>
                `;
            }).join('');
        }

        // 更新状态
        async function updateStatus() {
            if (!currentSelectedBook) return;

            try {
                const playback = await fetch(`${API_BASE_URL}/api/status/playback`).then(r => r.json());
                playbackStatus = playback;

                document.getElementById('playStatus').textContent =
                    playback.is_playing ? '▶️ 播放中' : '⏸ 未播放';
                document.getElementById('playStatus').className =
                    'status-value' + (playback.is_playing ? ' playing' : '');

                document.getElementById('currentChapter').textContent =
                    playback.current_chapter ? `第 ${playback.current_chapter} 章` : '-';

                document.getElementById('stopBtn').disabled = !playback.is_playing;

                renderChapters();
                await loadBooks();
            } catch (error) {
                console.error('更新状态失败:', error);
            }
        }

        // 显示确认模态框
        function showConfirmModal(message, callback) {
            document.getElementById('confirmMessage').textContent = message;
            confirmCallback = callback;
            document.getElementById('confirmModal').classList.add('show');
        }

        // 关闭确认模态框
        function closeConfirmModal() {
            document.getElementById('confirmModal').classList.remove('show');
            confirmCallback = null;
        }

        // 确认模态框操作
        function confirmModalAction() {
            if (typeof confirmCallback === 'function') {
                confirmCallback();
            }
            closeConfirmModal();
        }

        // 显示创建书籍模态框
        function showCreateBookModal() {
            document.getElementById('createBookModal').classList.add('show');
            updateBookPlan();

            // 监听章节数变化
            document.getElementById('chapterCount').addEventListener('input', updateBookPlan);
        }

        // 关闭创建书籍模态框
        function closeCreateBookModal() {
            document.getElementById('createBookModal').classList.remove('show');
        }

        // 更新书籍规划
        function updateBookPlan() {
            const chapterCount = parseInt(document.getElementById('chapterCount').value);

            if (chapterCount > 0) {
                document.getElementById('bookPlan').style.display = 'block';
                document.getElementById('planChapters').textContent = `${chapterCount} 章`;
            } else {
                document.getElementById('bookPlan').style.display = 'none';
            }
        }

        // 创建书籍
        async function createBook() {
            const name = document.getElementById('bookName').value.trim();
            const theme = document.getElementById('bookTheme').value.trim();
            const description = document.getElementById('bookDescription').value.trim();
            const chapterCount = parseInt(document.getElementById('chapterCount').value);
            const generateAll = document.getElementById('generateAllChapters').checked;

            if (!name || !theme) {
                alert('请填写书名和主题');
                return;
            }

            if (!chapterCount || chapterCount < 1) {
                alert('请填写章节数量（至少1章）');
                return;
            }

            try {
                const response = await fetch(`${API_BASE_URL}/api/books`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        name: name,
                        theme: theme,
                        description: description || null,
                        chapter_count: chapterCount
                    })
                });

                if (response.ok) {
                    showToast(`书籍《${name}》创建成功！`);
                    closeCreateBookModal();
                    document.getElementById('bookName').value = '';
                    document.getElementById('bookTheme').value = '';
                    document.getElementById('bookDescription').value = '';
                    document.getElementById('chapterCount').value = '';
                    document.getElementById('generateAllChapters').checked = false;
                    await loadBooks();
                    selectBook(name);

                    // 如果勾选了全部生成，则批量生成所有章节
                    if (generateAll) {
                        showToast('开始批量生成所有章节内容...');
                        await generateAllChaptersForBook(name, chapterCount);
                    }
                } else {
                    const error = await response.json();
                    showToast('创建失败: ' + error.detail, 'error');
                }
            } catch (error) {
                showToast('创建失败: ' + error.message, 'error');
            }
        }

        // 创建书籍并AI生成章节标题
        async function createBookAndGenerateTitles() {
            const name = document.getElementById('bookName').value.trim();
            const theme = document.getElementById('bookTheme').value.trim();
            const description = document.getElementById('bookDescription').value.trim();
            const chapterCount = parseInt(document.getElementById('chapterCount').value);
            const generateAll = document.getElementById('generateAllChapters').checked;

            if (!name || !theme) {
                alert('请填写书名和主题');
                return;
            }

            if (!chapterCount || chapterCount < 1) {
                alert('请填写章节数量（至少1章）');
                return;
            }

            try {
                // 先创建书籍
                const createResponse = await fetch(`${API_BASE_URL}/api/books`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        name: name,
                        theme: theme,
                        description: description || null,
                        chapter_count: chapterCount
                    })
                });

                if (!createResponse.ok) {
                    const error = await createResponse.json();
                    showToast('创建失败: ' + error.detail, 'error');
                    return;
                }

                showToast(`书籍《${name}》创建成功！正在生成章节标题...`);
                closeCreateBookModal();

                // 生成章节标题
                const titlesResponse = await fetch(`${API_BASE_URL}/api/books/${name}/generate_chapter_titles`, {
                    method: 'POST'
                });

                if (titlesResponse.ok) {
                    const result = await titlesResponse.json();
                    showToast(`成功生成${result.count}个章节标题！`);
                } else {
                    showToast('章节标题生成失败，但书籍已创建', 'error');
                }

                document.getElementById('bookName').value = '';
                document.getElementById('bookTheme').value = '';
                document.getElementById('bookDescription').value = '';
                document.getElementById('chapterCount').value = '';
                document.getElementById('generateAllChapters').checked = false;
                await loadBooks();
                selectBook(name);

                // 如果勾选了全部生成，则批量生成所有章节
                if (generateAll) {
                    showToast('开始批量生成所有章节内容...');
                    await generateAllChaptersForBook(name, chapterCount);
                }
            } catch (error) {
                showToast('操作失败: ' + error.message, 'error');
            }
        }

        // 批量生成所有章节
        async function generateAllChaptersForBook(bookName, chapterCount) {
            for (let i = 1; i <= chapterCount; i++) {
                try {
                    showToast(`正在生成第 ${i}/${chapterCount} 章...`);
                    await fetch(`${API_BASE_URL}/api/books/${bookName}/chapters/${i}/generate`, {
                        method: 'POST'
                    });
                    // 等待一小段时间，避免请求过快
                    await new Promise(resolve => setTimeout(resolve, 1000));
                } catch (error) {
                    console.error(`生成第${i}章失败:`, error);
                }
            }
            showToast('所有章节生成完成！');
            await loadChapters(bookName);
        }

        // 生成章节
        async function generateChapter(index) {
            if (!currentSelectedBook) return;

            try {
                const response = await fetch(`${API_BASE_URL}/api/books/${currentSelectedBook}/chapters/${index}/generate`, {
                    method: 'POST'
                });

                if (response.ok) {
                    showToast(`第 ${index} 章开始生成...`);
                    setTimeout(() => loadChapters(currentSelectedBook), 1000);
                } else {
                    const error = await response.json();
                    showToast(`生成失败: ${error.detail}`, 'error');
                }
            } catch (error) {
                showToast('生成失败: ' + error.message, 'error');
            }
        }

        // 一键生成未生成章节
        async function generateUnfinishedChapters() {
            if (!currentSelectedBook) {
                showToast('请先选择一本书！', 'error');
                return;
            }

            // 获取未生成的章节
            const unfinishedChapters = chapters.filter(ch => !ch.is_generated);

            if (unfinishedChapters.length === 0) {
                showToast('所有章节已生成！');
                return;
            }

            // 使用自定义确认模态框
            showConfirmModal(`确认生成 ${unfinishedChapters.length} 个未生成的章节吗？`, async () => {
                showToast(`开始批量生成 ${unfinishedChapters.length} 个章节...`);
                
                for (const chapter of unfinishedChapters) {
                    try {
                        showToast(`正在生成第 ${chapter.index} 章...`);
                        await fetch(`${API_BASE_URL}/api/books/${currentSelectedBook}/chapters/${chapter.index}/generate`, {
                            method: 'POST'
                        });
                        // 等待一小段时间，避免请求过快
                        await new Promise(resolve => setTimeout(resolve, 1000));
                    } catch (error) {
                        console.error(`生成第${chapter.index}章失败:`, error);
                        showToast(`生成第${chapter.index}章失败: ${error.message}`, 'error');
                    }
                }

                showToast('所有章节生成完成！');
                await loadChapters(currentSelectedBook);
            });
            
            return;

            // 确认后的逻辑已移至模态框回调函数中
        }

        // 播放章节
        async function readChapter(index) {
            if (!currentSelectedBook) return;

            try {
                // 立即显示播放中状态
                document.getElementById('playStatus').textContent = '▶️ 准备播放...';

                const response = await fetch(`${API_BASE_URL}/api/books/${currentSelectedBook}/chapters/${index}/read`, {
                    method: 'POST'
                });

                if (response.ok) {
                    showToast(`开始播放第 ${index} 章...`);
                    // 快速更新状态
                    setTimeout(updateStatus, 100);
                } else {
                    const error = await response.json();
                    showToast(`播放失败: ${error.detail}`, 'error');
                    setTimeout(updateStatus, 100);
                }
            } catch (error) {
                showToast('播放失败: ' + error.message, 'error');
                setTimeout(updateStatus, 100);
            }
        }

        // 停止播放
        async function stopPlayback() {
            try {
                // 立即禁用按钮，避免重复点击
                document.getElementById('stopBtn').disabled = true;
                document.getElementById('playStatus').textContent = '⏹ 停止中...';

                await fetch(`${API_BASE_URL}/api/playback/stop`, { method: 'POST' });
                showToast('已停止播放');

                // 立即更新UI
                setTimeout(updateStatus, 100);
            } catch (error) {
                showToast('停止失败: ' + error.message, 'error');
                document.getElementById('stopBtn').disabled = false;
            }
        }

        // 查看章节内容
        async function viewContent(index) {
            if (!currentSelectedBook) return;

            try {
                const response = await fetch(`${API_BASE_URL}/api/books/${currentSelectedBook}/chapters/${index}/content`);
                const result = await response.json();

                if (response.ok) {
                    document.getElementById('previewText').textContent = result.content;
                    document.getElementById('contentPreview').style.display = 'block';
                } else {
                    showToast(`加载失败: ${result.detail}`, 'error');
                }
            } catch (error) {
                showToast('加载失败: ' + error.message, 'error');
            }
        }

        // ================== 倒计时功能 ==================

        // 启动倒计时听书
        async function startCountdown() {
            if (!currentSelectedBook) {
                alert('请先选择一本书！');
                return;
            }

            const duration = parseInt(document.getElementById('countdownDuration').value);
            if (!duration || duration < 1) {
                alert('请输入有效的时长！');
                return;
            }

            try {
                const response = await fetch(`${API_BASE_URL}/api/countdown/start?book_name=${currentSelectedBook}&duration_minutes=${duration}`, {
                    method: 'POST'
                });

                if (response.ok) {
                    const result = await response.json();
                    showToast(`开始倒计时听书：${duration}分钟`);

                    // 切换UI
                    document.getElementById('countdownControls').style.display = 'none';
                    document.getElementById('countdownStatus').style.display = 'block';
                } else {
                    const error = await response.json();
                    showToast('启动失败: ' + error.detail, 'error');
                }
            } catch (error) {
                showToast('启动失败: ' + error.message, 'error');
            }
        }

        // 停止倒计时
        async function stopCountdown() {
            try {
                await fetch(`${API_BASE_URL}/api/countdown/stop`, { method: 'POST' });
                showToast('已停止倒计时听书');

                // 切换UI
                document.getElementById('countdownControls').style.display = 'block';
                document.getElementById('countdownStatus').style.display = 'none';
            } catch (error) {
                showToast('停止失败: ' + error.message, 'error');
            }
        }

        // 更新倒计时状态
        async function updateCountdownStatus() {
            try {
                const response = await fetch(`${API_BASE_URL}/api/countdown/status`);
                const status = await response.json();

                if (status.active) {
                    // 显示倒计时UI
                    if (document.getElementById('countdownControls').style.display !== 'none') {
                        document.getElementById('countdownControls').style.display = 'none';
                        document.getElementById('countdownStatus').style.display = 'block';
                    }

                    // 更新剩余时间
                    const minutes = Math.floor(status.remaining_seconds / 60);
                    const seconds = status.remaining_seconds % 60;
                    document.getElementById('remainingTime').textContent =
                        `${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`;

                    // 更新当前章节
                    document.getElementById('countdownChapter').textContent =
                        status.current_chapter ? `第 ${status.current_chapter} 章` : '准备中...';
                } else {
                    // 隐藏倒计时UI
                    if (document.getElementById('countdownStatus').style.display !== 'none') {
                        document.getElementById('countdownControls').style.display = 'block';
                        document.getElementById('countdownStatus').style.display = 'none';
                    }
                }
            } catch (error) {
                console.error('更新倒计时状态失败:', error);
            }
        }

        // 显示提示消息
        function showToast(message, type = 'success') {
            const color = type === 'error' ? '#dc3545' : '#28a745';
            const toast = document.createElement('div');
            toast.style.cssText = `
                position: fixed;
                top: 20px;
                right: 20px;
                background: ${color};
                color: white;
                padding: 15px 25px;
                border-radius: 8px;
                box-shadow: 0 4px 12px rgba(0,0,0,0.3);
                z-index: 9999;
                animation: slideIn 0.3s ease;
            `;
            toast.textContent = message;
            document.body.appendChild(toast);

            setTimeout(() => {
                toast.style.animation = 'slideOut 0.3s ease';
                setTimeout(() => toast.remove(), 300);
            }, 3000);
        }
        
        // ================== 听书历史功能 ==================
        
        // 加载书籍统计数据
        async function loadBookStatistics(bookName) {
            try {
                const response = await fetch(`${API_BASE_URL}/api/history/book/${bookName}/statistics`);
                const stats = await response.json();
                
                if (stats.message) {
                    document.getElementById('bookStatistics').style.display = 'none';
                    return;
                }
                
                document.getElementById('bookStatistics').style.display = 'block';
                document.getElementById('listenedChapters').textContent = stats.chapters_count || 0;
                document.getElementById('totalDuration').textContent = stats.formatted_duration || '0分钟';
            } catch (error) {
                console.error('加载统计数据失败:', error);
            }
        }
        
        // 加载最后听书位置
        async function loadLastPosition(bookName) {
            try {
                const response = await fetch(`${API_BASE_URL}/api/history/book/${bookName}/last-position`);
                const position = await response.json();
                
                if (position.message) {
                    document.getElementById('lastPositionRow').style.display = 'none';
                    lastPosition = null;
                    return;
                }
                
                lastPosition = position;
                document.getElementById('lastPositionRow').style.display = 'flex';
                document.getElementById('lastPosition').textContent = position.chapter_title;
            } catch (error) {
                console.error('加载最后位置失败:', error);
            }
        }
        
        // 继续上次听书
        async function continueLastPosition() {
            if (!lastPosition) {
                showToast('没有上次听书记录', 'error');
                return;
            }
            
            await readChapter(lastPosition.chapter_index);
        }
        
        // 加载听书历史
        async function loadHistory() {
            try {
                const response = await fetch(`${API_BASE_URL}/api/history/listening?limit=10`);
                const data = await response.json();
                
                renderHistory(data.records);
            } catch (error) {
                console.error('加载历史记录失败:', error);
            }
        }
        
        // 渲染历史记录
        function renderHistory(records) {
            const container = document.getElementById('historyList');
            
            if (!records || records.length === 0) {
                container.innerHTML = '<div class="empty-state">暂无听书记录</div>';
                return;
            }
            
            container.innerHTML = records.map(record => {
                const date = new Date(record.timestamp);
                const timeStr = `${date.getMonth() + 1}/${date.getDate()} ${String(date.getHours()).padStart(2, '0')}:${String(date.getMinutes()).padStart(2, '0')}`;
                const durationMin = Math.floor(record.duration_seconds / 60);
                const durationSec = record.duration_seconds % 60;
                const durationStr = durationMin > 0 ? `${durationMin}分${durationSec}秒` : `${durationSec}秒`;
                
                return `
                    <div class="history-item" onclick="selectBookAndChapter('${record.book_name}', ${record.chapter_index})">
                        <div class="history-book">📖 ${record.book_name}</div>
                        <div class="history-chapter">${record.chapter_title}</div>
                        <div class="history-time">${timeStr} · 听了 ${durationStr}</div>
                    </div>
                `;
            }).join('');
        }
        
        // 从历史记录选择书籍和章节
        async function selectBookAndChapter(bookName, chapterIndex) {
            if (currentSelectedBook !== bookName) {
                await selectBook(bookName);
            }
            // 滚动到章节列表并高亮显示
            setTimeout(() => {
                const chapterElements = document.querySelectorAll('.chapter-item');
                if (chapterElements[chapterIndex - 1]) {
                    chapterElements[chapterIndex - 1].scrollIntoView({ behavior: 'smooth', block: 'center' });
                }
            }, 500);
        }
        
        // 清空历史记录
        async function clearHistory() {
            if (!confirm('确认清空所有听书历史记录吗？')) {
                return;
            }
            
            try {
                await fetch(`${API_BASE_URL}/api/history/clear`, { method: 'DELETE' });
                showToast('历史记录已清空');
                await loadHistory();
                
                // 清空当前书籍的统计
                if (currentSelectedBook) {
                    document.getElementById('bookStatistics').style.display = 'none';
                    document.getElementById('lastPositionRow').style.display = 'none';
                }
            } catch (error) {
                showToast('清空失败: ' + error.message, 'error');
            }
        }

        // 页面加载时初始化
        init();