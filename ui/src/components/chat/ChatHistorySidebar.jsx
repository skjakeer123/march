import React, { useState, useMemo } from 'react';
import { MessageSquare, Plus, X, Search, ChevronRight, MoreVertical, Settings, Trash2, MessageCirclePlus } from 'lucide-react';

const ChatHistorySidebar = ({
  isOpen,
  onNewChat,
  onToggleChatSidebar,
  chatHistories,
  currentChatId,
  onSelectChat,
  userSubscription,
  user,
  onProfileClick,
  onOpenGeneralChat,
  onDeleteChat,
  onClearAllChats,
}) => {
  const [searchQuery, setSearchQuery] = useState('');

  const displayName = user?.user?.name || user?.user?.phone || 'User';
  const avatarInitials = displayName.substring(0, 2).toUpperCase();

  const handleNewChat = () => {
    if (onNewChat) {
      onNewChat();
    }
    if (onToggleChatSidebar) {
      onToggleChatSidebar();
    }
  };

  // Group chats by date
  const groupedChats = useMemo(() => {
    const now = new Date();
    const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    const yesterday = new Date(today);
    yesterday.setDate(yesterday.getDate() - 1);
    const lastWeek = new Date(today);
    lastWeek.setDate(lastWeek.getDate() - 7);

    const groups = {
      today: [],
      yesterday: [],
      lastWeek: [],
      older: []
    };

    chatHistories.forEach(chat => {
      // For now, we'll group by title or you can add timestamp to chat objects
      // Assuming recent chats are at the beginning of the array
      const index = chatHistories.indexOf(chat);
      if (index === 0) {
        groups.today.push(chat);
      } else if (index === 1) {
        groups.yesterday.push(chat);
      } else if (index <= 7) {
        groups.lastWeek.push(chat);
      } else {
        groups.older.push(chat);
      }
    });

    return groups;
  }, [chatHistories]);

  // Filter chats based on search
  const filteredChats = useMemo(() => {
    if (!searchQuery) return groupedChats;

    const filtered = {
      today: groupedChats.today.filter(chat => 
        chat.title.toLowerCase().includes(searchQuery.toLowerCase())
      ),
      yesterday: groupedChats.yesterday.filter(chat => 
        chat.title.toLowerCase().includes(searchQuery.toLowerCase())
      ),
      lastWeek: groupedChats.lastWeek.filter(chat => 
        chat.title.toLowerCase().includes(searchQuery.toLowerCase())
      ),
      older: groupedChats.older.filter(chat => 
        chat.title.toLowerCase().includes(searchQuery.toLowerCase())
      )
    };

    return filtered;
  }, [groupedChats, searchQuery]);

  // Handle delete chat
  const handleDeleteChat = (e, chatId) => {
    e.stopPropagation();
    if (onDeleteChat && window.confirm('Delete this chat? This cannot be undone.')) {
      onDeleteChat(chatId);
    }
  };

  // Render a group of chats
  const renderChatGroup = (title, chats, isFirst = false) => {
    if (chats.length === 0) return null;

    return (
      <div className={`${isFirst ? '' : 'mt-6'}`}>
        <h3 className="text-xs font-semibold text-gray-500 uppercase px-3 mb-2">
          {title}
        </h3>
        <div className="space-y-1">
          {chats.map((chat) => (
            <div
              key={chat.id}
              className={`relative group rounded-xl transition-all duration-200
                ${currentChatId === chat.id
                  ? 'bg-slate-800/70 border-l-4 border-cyan-500'
                  : 'hover:bg-slate-800/50'
                }`}
            >
              <button
                onClick={() => {
                  onSelectChat(chat.id);
                  if (onToggleChatSidebar) {
                    onToggleChatSidebar();
                  }
                }}
                className="w-full text-left p-3 pr-10"
                aria-label={`Open chat: ${chat.title}`}
              >
                <div className="flex-grow min-w-0">
                  <p className={`text-sm font-medium truncate ${
                    currentChatId === chat.id ? 'text-white' : 'text-gray-300'
                  }`}>
                    {chat.title}
                  </p>
                  <p className="text-xs text-gray-500 mt-1">
                    {chat.messages.length} messages
                  </p>
                </div>
              </button>
              {/* Delete button on hover */}
              {onDeleteChat && (
                <button
                  onClick={(e) => handleDeleteChat(e, chat.id)}
                  className="absolute right-2 top-1/2 -translate-y-1/2 p-1.5 text-gray-500 hover:text-red-400 opacity-0 group-hover:opacity-100 transition-all duration-200 rounded-lg hover:bg-red-500/10"
                  aria-label={`Delete chat: ${chat.title}`}
                  title="Delete chat"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              )}
            </div>
          ))}
        </div>
      </div>
    );
  };

  return (
    <>
      {/* Backdrop/Overlay - Click outside to close */}
      {isOpen && (
  <div
    className="fixed inset-y-0 left-0 w-[70%] sm:w-64 z-30"
    onClick={(e) => e.stopPropagation()}
  />
)}
      
      {/* Sidebar - 70% width on mobile, 64 (256px) on desktop */}
      <div
        className={`fixed inset-y-0 left-0 w-[70%] sm:w-64 backdrop-blur-xl bg-slate-900/95 shadow-2xl border-r border-slate-700/50 z-40 flex flex-col transition-transform duration-300 ease-in-out ${
          isOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
      {/* Header */}
      <div className="p-4 border-b border-slate-700/50">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-bold text-white flex items-center gap-2">
            <MessageSquare className="w-5 h-5" />
            Chats
          </h2>
          <div className="flex items-center gap-2">
            {onClearAllChats && chatHistories.length > 0 && (
              <button
                onClick={() => {
                  if (window.confirm('Are you sure you want to delete all chat history? This cannot be undone.')) {
                    onClearAllChats();
                  }
                }}
                className="p-2 text-gray-400 hover:text-red-400 transition-colors duration-200"
                aria-label="Clear all chats"
                title="Clear all history"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            )}
            <button
              onClick={onToggleChatSidebar}
              className="p-2 text-gray-400 hover:text-white transition-colors duration-200"
              aria-label="Close sidebar"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* New Chat Button */}
        {onOpenGeneralChat && (
          <button
            onClick={() => {
              onOpenGeneralChat();
              if (onToggleChatSidebar) {
                onToggleChatSidebar();
              }
            }}
            className="w-full flex items-center gap-3 p-3 bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-500 hover:to-blue-500 text-white rounded-xl transition-all duration-200 shadow-lg hover:shadow-xl"
            aria-label="Start new chat"
          >
            <MessageCirclePlus className="w-5 h-5" />
            <span className="font-medium">New Chat</span>
          </button>
        )}
      </div>
      {/* User Profile - Professional Version */}
<div className="p-4 border-b border-slate-700/50">
  <div
    onClick={onProfileClick}
    className="flex items-center justify-between p-3 rounded-2xl 
    bg-gradient-to-r from-slate-800/60 to-slate-900/60 
    hover:from-slate-700/70 hover:to-slate-800/70 
    transition-all duration-300 cursor-pointer group"
  >

    {/* LEFT SIDE */}
    <div className="flex items-center gap-3">

      {/* âœ… AVATAR ALWAYS BLUE */}
      <div className="w-10 h-10 rounded-full flex items-center justify-center text-white font-bold shadow-md transition
        bg-gradient-to-br from-cyan-400 to-blue-500 ring-2 ring-cyan-400/20">
        
        {localStorage.getItem("user")
          ? (() => {
              const name = JSON.parse(localStorage.getItem("user"))?.name || "User";
              const words = name.trim().split(" ").filter(Boolean);

              if (words.length === 1) {
                return words[0][0].toUpperCase(); // J
              } else {
                return (words[0][0] + words[1][0]).toUpperCase(); // SJ
              }
            })()
          : "U"}
      </div>

      {/* Name + Plan */}
      <div className="flex flex-col leading-tight">
        <span className="text-sm font-semibold text-white">
          {localStorage.getItem("user")
            ? JSON.parse(localStorage.getItem("user"))?.name || "User"
            : "User"}
        </span>

        {/* Only color changes */}
        <span className={`text-xs ${
          localStorage.getItem("user") &&
          JSON.parse(localStorage.getItem("user"))?.is_premium
            ? "text-yellow-400"
            : "text-gray-400"
        }`}>
          {localStorage.getItem("user") &&
           JSON.parse(localStorage.getItem("user"))?.is_premium
            ? "Premium"
            : "Free Plan"}
        </span>
      </div>
    </div>

    {/* RIGHT SIDE */}
    <div className="flex items-center gap-2">

      {/* â­ ONLY STAR FOR PREMIUM */}
      {localStorage.getItem("user") &&
       JSON.parse(localStorage.getItem("user"))?.is_premium ? (
        <span className="text-yellow-400 text-lg">⭐</span>
      ) : (
        <span className="px-2 py-0.5 text-[10px] font-semibold rounded-full 
          bg-slate-700 text-gray-300">
          FREE
        </span>
      )}

      <ChevronRight className="w-4 h-4 text-gray-500 group-hover:text-white transition" />
    </div>
  </div>
</div>
 

      {/* Search */}
      <div className="p-4">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-500" />
          <input 
            type="text"
            placeholder="Search chats..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-10 pr-4 py-2 bg-slate-800 border border-slate-700 text-gray-200 placeholder-gray-500 rounded-lg focus:outline-none focus:border-cyan-500 transition-colors text-sm"
            aria-label="Search chats"
          />
        </div>
      </div>

      <div className="flex-grow overflow-y-auto px-3 py-2">

  {chatHistories.length === 0 ? (
    <p className="text-gray-500 text-center mt-10">No chats</p>
  ) : (
    <div className="space-y-2">

      {chatHistories.map((chat) => {
        const preview =
          chat.messages?.[0]?.content?.slice(0, 40) || "New Chat";

        return (
          <div
            key={chat.id}
            onClick={() => {
              onSelectChat(chat.id);
              if (onToggleChatSidebar) {
                onToggleChatSidebar();
              }
            }}
           className="cursor-pointer px-2 py-1 text-sm text-gray-300 hover:bg-slate-800/60 hover:text-white transition-all duration-150"
          >
            {preview}
          </div>
        );
      })}

    </div>
  )}

</div>
      {/* Footer */}
      <div className="p-4 border-t border-slate-700/50 mt-auto">
        <a 
          href="https://www.hyperionai.io" 
          target="_blank" 
          rel="noopener noreferrer"
          className="block text-center text-xs text-gray-500 hover:text-white transition-colors duration-200"
        >
          Powered by <span className="text-cyan-400 font-medium">Hyperion AI</span>
        </a>
      </div>
    </div>
    </>
  );
};

export default ChatHistorySidebar;
