/** 店铺管理页（V2-M1 F1）：店铺 CRUD + 成员角色 + 店铺名归并确认 */

import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Plus, Trash2, CheckCircle2, UserPlus, ExternalLink } from "lucide-react";
import { api } from "../lib/api";
import { Card, Badge } from "../components/ui";
import { AsyncState } from "../components/ui/AsyncState";
import Topbar from "../components/layout/Topbar";
import { invalidateStores } from "../lib/storeFilter";

interface Store {
  id: number;
  store_id: string;
  store_name: string;
  platform: string;
  owner: string | null;
  status: string;
  voice_count: number;
  product_count: number;
  good_review_rate: number | null;
  order_count: number;
  return_rate: number | null;
  member_count: number;
  pending_aliases: number;
}

interface Member {
  id: number;
  user_id: string;
  display_name: string | null;
  role: string;
  is_admin: boolean;
}

interface Alias {
  id: number;
  alias: string;
  source: string;
  confirmed: boolean;
}

const ROLES = ["product_manager", "department_manager", "store_manager", "operator"];
const ROLE_LABEL: Record<string, string> = {
  product_manager: "产品经理",
  department_manager: "部门经理",
  store_manager: "店长",
  operator: "运营",
};

export default function StoreAdmin() {
  const [stores, setStores] = useState<Store[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [detail, setDetail] = useState<Store & { members: Member[]; aliases: Alias[] } | null>(null);

  // 新建店铺表单
  const [newStore, setNewStore] = useState({ store_id: "", store_name: "", platform: "tmall", owner: "" });

  const refresh = useCallback(async () => {
    try {
      const list = (await api.stores()) as Store[];
      setStores(list);
      invalidateStores();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  const openDetail = async (id: number) => {
    const d = await api.storeDetail(id);
    setDetail(d);
  };

  const handleCreate = async () => {
    if (!newStore.store_id) return;
    try {
      await api.createStore({
        store_id: newStore.store_id,
        store_name: newStore.store_name || newStore.store_id,
        platform: newStore.platform,
        owner: newStore.owner || null,
      });
      setNewStore({ store_id: "", store_name: "", platform: "tmall", owner: "" });
      await refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  };

  const handleDelete = async (id: number) => {
    if (!window.confirm("确认删除该店铺？关联的成员/别名一并删除。")) return;
    await api.deleteStore(id);
    setDetail(null);
    await refresh();
  };

  const handleAddMember = async () => {
    if (!detail) return;
    const uid = window.prompt("用户标识 user_id");
    if (!uid) return;
    await api.addMember(detail.id, { user_id: uid, role: "operator" });
    setDetail(await api.storeDetail(detail.id));
  };

  const handleRemoveMember = async (mid: number) => {
    if (!detail) return;
    await api.removeMember(detail.id, mid);
    setDetail(await api.storeDetail(detail.id));
  };

  const handleConfirmAlias = async (aid: number, confirmed: boolean) => {
    if (!detail) return;
    await api.confirmAlias(detail.id, aid, { confirmed });
    setDetail(await api.storeDetail(detail.id));
  };

  if (loading) return <AsyncState msg="加载中…" />;
  if (error) return <AsyncState msg={error} error />;

  return (
    <div>
      <Topbar title="店铺管理" subtitle="店铺 CRUD / 成员角色 / 店铺名归并确认" />

      <div className="px-6 pt-5 pb-6 grid grid-cols-3 gap-3 items-start">
        {/* 店铺列表 */}
        <div className="col-span-2 space-y-3">
          <Card title="店铺列表" hint="含店内商品 / 声量 / 好评率 / 退货率统计">
            <div className="overflow-x-auto">
              <table className="w-full text-[12px]">
                <thead>
                  <tr className="text-left text-ink-3 border-b border-border">
                    <th className="py-2 pr-2 font-medium">店铺</th>
                    <th className="py-2 pr-2 font-medium">平台</th>
                    <th className="py-2 pr-2 font-medium text-right">商品</th>
                    <th className="py-2 pr-2 font-medium text-right">声量</th>
                    <th className="py-2 pr-2 font-medium text-right">好评率</th>
                    <th className="py-2 pr-2 font-medium text-right">订单</th>
                    <th className="py-2 pr-2 font-medium text-right">退货率</th>
                    <th className="py-2 pr-2 font-medium text-right">待确认别名</th>
                    <th className="py-2 font-medium"></th>
                  </tr>
                </thead>
                <tbody>
                  {stores.map((s) => (
                    <tr key={s.id} className="border-b border-border/50 hover:bg-bg">
                      <td className="py-2 pr-2">
                        <button
                          className="text-primary hover:underline font-medium"
                          onClick={() => openDetail(s.id)}
                        >
                          {s.store_name}
                        </button>
                        <Link
                          to={`/stores/${s.id}`}
                          className="ml-1.5 inline-flex items-center gap-0.5 text-[11px] text-ink-3 hover:text-primary"
                          title="进入店铺页"
                        >
                          <ExternalLink size={11} />
                        </Link>
                        <div className="text-[11px] text-ink-3">{s.store_id}</div>
                      </td>
                      <td className="py-2 pr-2 text-ink-2">{s.platform}</td>
                      <td className="py-2 pr-2 text-right">{s.product_count}</td>
                      <td className="py-2 pr-2 text-right">{s.voice_count}</td>
                      <td className="py-2 pr-2 text-right">
                        {s.good_review_rate != null ? `${s.good_review_rate}%` : "-"}
                      </td>
                      <td className="py-2 pr-2 text-right">{s.order_count}</td>
                      <td className="py-2 pr-2 text-right">
                        {s.return_rate != null ? <Badge tone={s.return_rate > 5 ? "red" : "green"}>{s.return_rate}%</Badge> : "-"}
                      </td>
                      <td className="py-2 pr-2 text-right">
                        {s.pending_aliases > 0 ? (
                          <Badge tone="amber">{s.pending_aliases} 条待确认</Badge>
                        ) : (
                          "-"
                        )}
                      </td>
                      <td className="py-2 text-right">
                        <button
                          className="text-ink-3 hover:text-neg"
                          onClick={() => handleDelete(s.id)}
                          title="删除"
                        >
                          <Trash2 size={14} />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>

          {/* 新建店铺 */}
          <Card title="新建店铺" hint="或由数据导入按店铺名自动归并建店">
            <div className="flex items-end gap-2">
              <div className="flex-1">
                <div className="text-[11px] font-semibold text-ink-2 mb-1">store_id（核心店名）</div>
                <input
                  value={newStore.store_id}
                  onChange={(e) => setNewStore({ ...newStore, store_id: e.target.value })}
                  className="w-full border border-border rounded px-2.5 py-1.5 text-[12px] focus:outline-none focus:border-primary"
                />
              </div>
              <div className="flex-1">
                <div className="text-[11px] font-semibold text-ink-2 mb-1">展示店名</div>
                <input
                  value={newStore.store_name}
                  onChange={(e) => setNewStore({ ...newStore, store_name: e.target.value })}
                  className="w-full border border-border rounded px-2.5 py-1.5 text-[12px] focus:outline-none focus:border-primary"
                />
              </div>
              <div>
                <div className="text-[11px] font-semibold text-ink-2 mb-1">平台</div>
                <select
                  value={newStore.platform}
                  onChange={(e) => setNewStore({ ...newStore, platform: e.target.value })}
                  className="border border-border rounded px-2 py-1.5 text-[12px] focus:outline-none focus:border-primary"
                >
                  <option value="tmall">天猫</option>
                  <option value="jd">京东</option>
                  <option value="douyin">抖音</option>
                  <option value="other">其他</option>
                </select>
              </div>
              <button
                onClick={handleCreate}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded bg-primary text-white text-[12px] hover:bg-primary-hover"
              >
                <Plus size={14} /> 创建
              </button>
            </div>
          </Card>
        </div>

        {/* 店铺详情：成员 + 别名 */}
        <div className="col-span-1 space-y-3">
          {detail ? (
            <>
              <Card title={`成员 · ${detail.store_name}`} hint="一人可绑多店">
                <div className="space-y-2">
                  {detail.members.length === 0 && (
                    <div className="text-[12px] text-ink-3">暂无成员</div>
                  )}
                  {detail.members.map((m) => (
                    <div key={m.id} className="flex items-center justify-between gap-2 py-1 border-b border-border/50 last:border-0">
                      <div>
                        <div className="text-[12px] font-medium">{m.display_name || m.user_id}</div>
                        <div className="text-[11px] text-ink-3">{ROLE_LABEL[m.role] || m.role}{m.is_admin ? " · 管理员" : ""}</div>
                      </div>
                      <button className="text-ink-3 hover:text-neg" onClick={() => handleRemoveMember(m.id)}>
                        <Trash2 size={13} />
                      </button>
                    </div>
                  ))}
                  <button
                    onClick={handleAddMember}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded border border-border text-[12px] hover:border-primary hover:text-primary"
                  >
                    <UserPlus size={13} /> 添加成员
                  </button>
                </div>
              </Card>

              <Card title="店铺名归并" hint="别名 → 店铺映射缓存">
                <div className="space-y-2">
                  {detail.aliases.length === 0 && (
                    <div className="text-[12px] text-ink-3">无别名记录</div>
                  )}
                  {detail.aliases.map((a) => (
                    <div key={a.id} className="flex items-center justify-between gap-2 py-1 border-b border-border/50 last:border-0">
                      <div className="min-w-0">
                        <div className="text-[12px] truncate">{a.alias}</div>
                        <div className="text-[11px] text-ink-3">来源：{a.source}</div>
                      </div>
                      {a.confirmed ? (
                        <Badge tone="green">已确认</Badge>
                      ) : (
                        <button
                          className="inline-flex items-center gap-1 text-primary text-[12px] hover:underline"
                          onClick={() => handleConfirmAlias(a.id, true)}
                        >
                          <CheckCircle2 size={13} /> 确认归并
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              </Card>
            </>
          ) : (
            <Card title="店铺详情">
              <div className="text-[12px] text-ink-3">点击左侧店铺名查看成员与别名归并</div>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
