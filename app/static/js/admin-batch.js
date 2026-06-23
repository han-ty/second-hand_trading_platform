/**
 * Vue 3 管理后台批量操作组件（占位，第四阶段实现）
 * 功能：批量审核、批量下架、筛选
 */
const AdminBatchApp = {
    data() {
        return {
            selectedIds: [],
            selectAll: false,
            items: [],
            filter: '',
            loading: false,
        };
    },
    methods: {
        toggleSelectAll() {
            this.selectAll = !this.selectAll;
            this.selectedIds = this.selectAll ? this.items.map(i => i.id) : [];
        },
        async batchAction(action) {
            if (this.selectedIds.length === 0) {
                alert('请先选择项目');
                return;
            }
            if (!confirm(`确认对选中的 ${this.selectedIds.length} 项执行"${action}"操作？`)) return;
            this.loading = true;
            try {
                const res = await fetch('/admin/api/batch', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ ids: this.selectedIds, action }),
                });
                const data = await res.json();
                if (data.success) {
                    alert(`操作成功：${data.affected} 项已处理`);
                    location.reload();
                }
            } catch (err) {
                alert('操作失败：' + err.message);
            } finally {
                this.loading = false;
            }
        },
    },
};
