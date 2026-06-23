/**
 * Vue 3 发布商品表单组件（占位，第二阶段实现）
 * 功能：图片上传预览、拖拽排序、分类实时推荐、表单实时校验
 */
const PublishFormApp = {
    data() {
        return {
            form: {
                title: '',
                description: '',
                category_id: '',
                condition: '',
                original_price: '',
                price: '',
                trade_method: [],
                contact: '',
            },
            images: [],           // 已上传图片 URL 列表
            imageFiles: [],       // 待上传文件列表
            recommendedCategory: null,  // 分类推荐结果
            errors: {},           // 字段校验错误
            submitting: false,
        };
    },
    computed: {
        isValid() {
            return this.form.title.length > 0
                && this.form.description.length > 0
                && this.images.length >= 1
                && this.form.category_id
                && this.form.condition
                && this.form.price > 0;
        },
    },
    methods: {
        addImages(event) {
            const files = Array.from(event.target.files);
            if (this.images.length + files.length > 9) {
                alert('最多上传 9 张图片');
                return;
            }
            files.forEach(file => {
                const url = URL.createObjectURL(file);
                this.imageFiles.push(file);
                this.images.push(url);
            });
        },
        removeImage(index) {
            this.images.splice(index, 1);
            this.imageFiles.splice(index, 1);
        },
        async recommendCategory() {
            if (this.form.title.length < 2) return;
            try {
                const res = await fetch('/api/nlp/recommend-category', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ title: this.form.title }),
                });
                const data = await res.json();
                this.recommendedCategory = data;
            } catch (err) {
                console.error('分类推荐失败:', err);
            }
        },
        applyRecommendation() {
            if (this.recommendedCategory) {
                this.form.category_id = this.recommendedCategory.category_id;
            }
        },
        validate() {
            this.errors = {};
            if (!this.form.title) this.errors.title = '请输入商品标题';
            if (this.form.title.length > 60) this.errors.title = '标题不能超过60字';
            if (!this.form.description) this.errors.description = '请输入商品描述';
            if (this.images.length < 1) this.errors.images = '请至少上传1张图片';
            if (!this.form.category_id) this.errors.category_id = '请选择分类';
            if (!this.form.condition) this.errors.condition = '请选择成色';
            if (!this.form.price || this.form.price <= 0) this.errors.price = '请输入有效售价';
            return Object.keys(this.errors).length === 0;
        },
        async submitForm() {
            if (!this.validate()) return;
            this.submitting = true;
            try {
                const formData = new FormData();
                Object.entries(this.form).forEach(([k, v]) => formData.append(k, v));
                this.imageFiles.forEach(f => formData.append('images', f));

                const res = await fetch('/api/products', {
                    method: 'POST',
                    body: formData,
                });
                if (!res.ok) {
                    const data = await res.json();
                    throw new Error(data.message || '提交失败');
                }
                window.location.href = '/product/my';
            } catch (err) {
                alert(err.message);
            } finally {
                this.submitting = false;
            }
        },
    },
};
