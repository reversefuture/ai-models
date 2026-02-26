# Supabase Row Level Security (RLS) 策略

本文档说明如何在 Supabase 中配置 Row Level Security (RLS) 以保护用户数据。

## 前提条件

1. 已在 Supabase 创建项目
2. 已配置环境变量 `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`

## 启用 RLS

在 Supabase SQL Editor 中执行以下命令，为所有用户相关的表启用 RLS：

```sql
-- 启用 RLS
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE models ENABLE ROW LEVEL SECURITY;
ALTER TABLE tasks ENABLE ROW LEVEL SECURITY;
ALTER TABLE task_results ENABLE ROW LEVEL SECURITY;
ALTER TABLE quotas ENABLE ROW LEVEL SECURITY;
ALTER TABLE subscriptions ENABLE ROW LEVEL SECURITY;
ALTER TABLE payment_orders ENABLE ROW LEVEL SECURITY;
```

## RLS 策略

### 1. users 表

```sql
-- 用户只能查看和修改自己的数据
CREATE POLICY "Users can view own data" ON users
  FOR SELECT
  USING (auth.uid()::text = supabase_user_id);

CREATE POLICY "Users can update own data" ON users
  FOR UPDATE
  USING (auth.uid()::text = supabase_user_id)
  WITH CHECK (auth.uid()::text = supabase_user_id);

-- Service role 可以访问所有用户数据
CREATE POLICY "Service role can access all users" ON users
  FOR ALL
  USING (auth.role() = 'service_role');
```

### 2. models 表（模特图片）

```sql
-- 用户只能查看自己的模特
CREATE POLICY "Users can view own models" ON models
  FOR SELECT
  USING (
    user_id IN (
      SELECT id FROM users WHERE supabase_user_id = auth.uid()::text
    )
  );

-- 用户可以创建自己的模特
CREATE POLICY "Users can create own models" ON models
  FOR INSERT
  WITH CHECK (
    user_id IN (
      SELECT id FROM users WHERE supabase_user_id = auth.uid()::text
    )
  );

-- 用户可以更新自己的模特
CREATE POLICY "Users can update own models" ON models
  FOR UPDATE
  USING (
    user_id IN (
      SELECT id FROM users WHERE supabase_user_id = auth.uid()::text
    )
  )
  WITH CHECK (
    user_id IN (
      SELECT id FROM users WHERE supabase_user_id = auth.uid()::text
    )
  );

-- 用户可以删除自己的模特
CREATE POLICY "Users can delete own models" ON models
  FOR DELETE
  USING (
    user_id IN (
      SELECT id FROM users WHERE supabase_user_id = auth.uid()::text
    )
  );

-- Service role 可以访问所有模特
CREATE POLICY "Service role can access all models" ON models
  FOR ALL
  USING (auth.role() = 'service_role');
```

### 3. tasks 表（换装任务）

```sql
-- 用户只能查看自己的任务
CREATE POLICY "Users can view own tasks" ON tasks
  FOR SELECT
  USING (
    user_id IN (
      SELECT id FROM users WHERE supabase_user_id = auth.uid()::text
    )
  );

-- 用户可以创建自己的任务
CREATE POLICY "Users can create own tasks" ON tasks
  FOR INSERT
  WITH CHECK (
    user_id IN (
      SELECT id FROM users WHERE supabase_user_id = auth.uid()::text
    )
  );

-- 用户可以更新自己的任务
CREATE POLICY "Users can update own tasks" ON tasks
  FOR UPDATE
  USING (
    user_id IN (
      SELECT id FROM users WHERE supabase_user_id = auth.uid()::text
    )
  );

-- Service role 可以访问所有任务
CREATE POLICY "Service role can access all tasks" ON tasks
  FOR ALL
  USING (auth.role() = 'service_role');
```

### 4. task_results 表（任务结果）

```sql
-- 通过 tasks 表关联，用户只能查看自己任务的结果
CREATE POLICY "Users can view own task results" ON task_results
  FOR SELECT
  USING (
    task_id IN (
      SELECT id FROM tasks WHERE user_id IN (
        SELECT id FROM users WHERE supabase_user_id = auth.uid()::text
      )
    )
  );

-- Service role 可以访问所有结果
CREATE POLICY "Service role can access all results" ON task_results
  FOR ALL
  USING (auth.role() = 'service_role');
```

### 5. quotas 表（用户配额）

```sql
-- 用户只能查看自己的配额
CREATE POLICY "Users can view own quota" ON quotas
  FOR SELECT
  USING (
    user_id IN (
      SELECT id FROM users WHERE supabase_user_id = auth.uid()::text
    )
  );

-- Service role 可以访问所有配额
CREATE POLICY "Service role can access all quotas" ON quotas
  FOR ALL
  USING (auth.role() = 'service_role');
```

### 6. subscriptions 表（用户订阅）

```sql
-- 用户只能查看自己的订阅
CREATE POLICY "Users can view own subscription" ON subscriptions
  FOR SELECT
  USING (
    user_id IN (
      SELECT id FROM users WHERE supabase_user_id = auth.uid()::text
    )
  );

-- Service role 可以访问所有订阅
CREATE POLICY "Service role can access all subscriptions" ON subscriptions
  FOR ALL
  USING (auth.role() = 'service_role');
```

### 7. payment_orders 表（支付订单）

```sql
-- 用户只能查看自己的订单
CREATE POLICY "Users can view own orders" ON payment_orders
  FOR SELECT
  USING (
    user_id IN (
      SELECT id FROM users WHERE supabase_user_id = auth.uid()::text
    )
  );

-- 用户可以创建自己的订单
CREATE POLICY "Users can create own orders" ON payment_orders
  FOR INSERT
  WITH CHECK (
    user_id IN (
      SELECT id FROM users WHERE supabase_user_id = auth.uid()::text
    )
  );

-- Service role 可以访问所有订单
CREATE POLICY "Service role can access all orders" ON payment_orders
  FOR ALL
  USING (auth.role() = 'service_role');
```

## 函数：获取当前用户 ID

创建一个辅助函数来从 Supabase auth.uid() 获取我们系统中的 user_id：

```sql
CREATE OR REPLACE FUNCTION get_current_user_id()
RETURNS INTEGER AS $$
  SELECT id FROM users WHERE supabase_user_id = auth.uid()::text
  LIMIT 1;
$$ LANGUAGE sql SECURITY DEFINER;

-- 授权给所有用户
GRANT EXECUTE ON FUNCTION get_current_user_id() TO anon, authenticated;
```

## 简化的策略（使用辅助函数）

使用上面的辅助函数，可以简化 RLS 策略：

```sql
-- 例如 models 表的策略可以简化为：
CREATE POLICY "Users can view own models" ON models
  FOR SELECT
  USING (user_id = get_current_user_id());

CREATE POLICY "Users can create own models" ON models
  FOR INSERT
  WITH CHECK (user_id = get_current_user_id());
```

## 验证 RLS

创建一些测试用例来验证 RLS 是否正常工作：

```sql
-- 1. 以普通用户身份测试
SET LOCAL jwt.claims.sub = 'test-user-id';

-- 应该能看到自己的数据
SELECT * FROM users WHERE supabase_user_id = 'test-user-id';

-- 不应该看到其他用户的数据
SELECT * FROM users WHERE supabase_user_id != 'test-user-id';

-- 2. 以 service role 身份测试（应该能看到所有数据）
-- 这需要在代码中使用 service_role_key 进行测试
```

## 注意事项

1. **性能考虑**: RLS 策略会对每个查询添加条件，确保相关列（如 `supabase_user_id`, `user_id`）已建立索引。

2. **service_role**: 后端代码使用 service_role_key 时，可以绕过 RLS 限制，确保只在服务端使用此密钥。

3. **首次登录**: 用户首次通过 Supabase 登录时，会在我们的 users 表中自动创建记录（参考 `app/api/deps.py` 中的 `_create_user_from_supabase` 函数）。

4. **数据迁移**: 如果有现有用户数据，需要先迁移到 Supabase Auth，然后更新 `supabase_user_id` 字段。

## 回滚 RLS

如果需要禁用 RLS：

```sql
ALTER TABLE users DISABLE ROW LEVEL SECURITY;
ALTER TABLE models DISABLE ROW LEVEL SECURITY;
ALTER TABLE tasks DISABLE ROW LEVEL SECURITY;
ALTER TABLE task_results DISABLE ROW LEVEL SECURITY;
ALTER TABLE quotas DISABLE ROW LEVEL SECURITY;
ALTER TABLE subscriptions DISABLE ROW LEVEL SECURITY;
ALTER TABLE payment_orders DISABLE ROW LEVEL SECURITY;
```
