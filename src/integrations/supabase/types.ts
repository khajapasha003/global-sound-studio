export type Json =
  | string
  | number
  | boolean
  | null
  | { [key: string]: Json | undefined }
  | Json[]

export type Database = {
  // Allows to automatically instantiate createClient with right options
  // instead of createClient<Database, { PostgrestVersion: 'XX' }>(URL, KEY)
  __InternalSupabase: {
    PostgrestVersion: "14.15"
  }
  public: {
    Tables: {
      analytics_events: {
        Row: {
          element_id: string | null
          event_type: string
          id: string
          metadata: Json | null
          page: string
          ts: string | null
        }
        Insert: {
          element_id?: string | null
          event_type: string
          id?: string
          metadata?: Json | null
          page: string
          ts?: string | null
        }
        Update: {
          element_id?: string | null
          event_type?: string
          id?: string
          metadata?: Json | null
          page?: string
          ts?: string | null
        }
        Relationships: []
      }
      audit_logs: {
        Row: {
          action: string
          actor_id: string | null
          created_at: string | null
          id: string
          payload: Json | null
          resource: string | null
        }
        Insert: {
          action: string
          actor_id?: string | null
          created_at?: string | null
          id?: string
          payload?: Json | null
          resource?: string | null
        }
        Update: {
          action?: string
          actor_id?: string | null
          created_at?: string | null
          id?: string
          payload?: Json | null
          resource?: string | null
        }
        Relationships: []
      }
      channel_stats: {
        Row: {
          day: string
          id: string
          lang: string
          subscribers: number
          total_views: number
          video_count: number
        }
        Insert: {
          day: string
          id?: string
          lang: string
          subscribers?: number
          total_views?: number
          video_count?: number
        }
        Update: {
          day?: string
          id?: string
          lang?: string
          subscribers?: number
          total_views?: number
          video_count?: number
        }
        Relationships: []
      }
      dns_alert_configs: {
        Row: {
          alert_on_dns_change: boolean
          alert_on_ssl_failure: boolean
          created_at: string | null
          domain: string
          email_alerts_enabled: boolean
          email_recipients: string[] | null
          id: string
          last_known_ip: string | null
          last_known_ssl_valid: boolean | null
          updated_at: string | null
          webhook_alerts_enabled: boolean
          webhook_urls: string[] | null
        }
        Insert: {
          alert_on_dns_change?: boolean
          alert_on_ssl_failure?: boolean
          created_at?: string | null
          domain?: string
          email_alerts_enabled?: boolean
          email_recipients?: string[] | null
          id?: string
          last_known_ip?: string | null
          last_known_ssl_valid?: boolean | null
          updated_at?: string | null
          webhook_alerts_enabled?: boolean
          webhook_urls?: string[] | null
        }
        Update: {
          alert_on_dns_change?: boolean
          alert_on_ssl_failure?: boolean
          created_at?: string | null
          domain?: string
          email_alerts_enabled?: boolean
          email_recipients?: string[] | null
          id?: string
          last_known_ip?: string | null
          last_known_ssl_valid?: boolean | null
          updated_at?: string | null
          webhook_alerts_enabled?: boolean
          webhook_urls?: string[] | null
        }
        Relationships: []
      }
      events: {
        Row: {
          id: string
          lang: string
          level: string
          message: string
          song_id: string | null
          stage: string
          ts: string
        }
        Insert: {
          id?: string
          lang?: string
          level?: string
          message: string
          song_id?: string | null
          stage?: string
          ts?: string
        }
        Update: {
          id?: string
          lang?: string
          level?: string
          message?: string
          song_id?: string | null
          stage?: string
          ts?: string
        }
        Relationships: [
          {
            foreignKeyName: "events_song_id_fkey"
            columns: ["song_id"]
            isOneToOne: false
            referencedRelation: "songs"
            referencedColumns: ["id"]
          },
        ]
      }
      ig_posts: {
        Row: {
          error: string
          id: string
          ig_media_id: string | null
          permalink: string
          posted_at: string | null
          status: string
          video_id: string
        }
        Insert: {
          error?: string
          id?: string
          ig_media_id?: string | null
          permalink?: string
          posted_at?: string | null
          status?: string
          video_id: string
        }
        Update: {
          error?: string
          id?: string
          ig_media_id?: string | null
          permalink?: string
          posted_at?: string | null
          status?: string
          video_id?: string
        }
        Relationships: [
          {
            foreignKeyName: "ig_posts_video_id_fkey"
            columns: ["video_id"]
            isOneToOne: false
            referencedRelation: "videos"
            referencedColumns: ["id"]
          },
        ]
      }
      mla_rollout: {
        Row: {
          created_at: string | null
          id: string
          notes: string | null
          retention_score: number | null
          song_id: string | null
          stage: number
          updated_at: string | null
        }
        Insert: {
          created_at?: string | null
          id?: string
          notes?: string | null
          retention_score?: number | null
          song_id?: string | null
          stage?: number
          updated_at?: string | null
        }
        Update: {
          created_at?: string | null
          id?: string
          notes?: string | null
          retention_score?: number | null
          song_id?: string | null
          stage?: number
          updated_at?: string | null
        }
        Relationships: [
          {
            foreignKeyName: "mla_rollout_song_id_fkey"
            columns: ["song_id"]
            isOneToOne: false
            referencedRelation: "songs"
            referencedColumns: ["id"]
          },
        ]
      }
      newsletter_subscriptions: {
        Row: {
          created_at: string | null
          email: string
          id: string
          source: string | null
          whatsapp: string | null
        }
        Insert: {
          created_at?: string | null
          email: string
          id?: string
          source?: string | null
          whatsapp?: string | null
        }
        Update: {
          created_at?: string | null
          email?: string
          id?: string
          source?: string | null
          whatsapp?: string | null
        }
        Relationships: []
      }
      shorts: {
        Row: {
          id: string
          idx: number
          path: string
          publish_at: string | null
          video_id: string
          youtube_id: string | null
        }
        Insert: {
          id?: string
          idx: number
          path?: string
          publish_at?: string | null
          video_id: string
          youtube_id?: string | null
        }
        Update: {
          id?: string
          idx?: number
          path?: string
          publish_at?: string | null
          video_id?: string
          youtube_id?: string | null
        }
        Relationships: [
          {
            foreignKeyName: "shorts_video_id_fkey"
            columns: ["video_id"]
            isOneToOne: false
            referencedRelation: "videos"
            referencedColumns: ["id"]
          },
        ]
      }
      songs: {
        Row: {
          created_at: string
          id: string
          notes: string
          slug: string
          title: string
          topic: string
        }
        Insert: {
          created_at?: string
          id?: string
          notes?: string
          slug: string
          title?: string
          topic: string
        }
        Update: {
          created_at?: string
          id?: string
          notes?: string
          slug?: string
          title?: string
          topic?: string
        }
        Relationships: []
      }
      user_roles: {
        Row: {
          id: string
          role: Database["public"]["Enums"]["app_role"]
          user_id: string
        }
        Insert: {
          id?: string
          role?: Database["public"]["Enums"]["app_role"]
          user_id: string
        }
        Update: {
          id?: string
          role?: Database["public"]["Enums"]["app_role"]
          user_id?: string
        }
        Relationships: []
      }
      video_stats: {
        Row: {
          comments: number
          day: string
          id: string
          likes: number
          video_id: string
          views: number
        }
        Insert: {
          comments?: number
          day: string
          id?: string
          likes?: number
          video_id: string
          views?: number
        }
        Update: {
          comments?: number
          day?: string
          id?: string
          likes?: number
          video_id?: string
          views?: number
        }
        Relationships: [
          {
            foreignKeyName: "video_stats_video_id_fkey"
            columns: ["video_id"]
            isOneToOne: false
            referencedRelation: "videos"
            referencedColumns: ["id"]
          },
        ]
      }
      videos: {
        Row: {
          description: string
          duration_sec: number
          error: string
          id: string
          ig_status: string
          job_dir: string
          lang: string
          publish_at: string | null
          published_at: string | null
          song_id: string
          stage: string
          tags: Json
          thumb_path: string
          title: string
          updated_at: string
          video_path: string
          youtube_id: string | null
        }
        Insert: {
          description?: string
          duration_sec?: number
          error?: string
          id?: string
          ig_status?: string
          job_dir?: string
          lang: string
          publish_at?: string | null
          published_at?: string | null
          song_id: string
          stage?: string
          tags?: Json
          thumb_path?: string
          title?: string
          updated_at?: string
          video_path?: string
          youtube_id?: string | null
        }
        Update: {
          description?: string
          duration_sec?: number
          error?: string
          id?: string
          ig_status?: string
          job_dir?: string
          lang?: string
          publish_at?: string | null
          published_at?: string | null
          song_id?: string
          stage?: string
          tags?: Json
          thumb_path?: string
          title?: string
          updated_at?: string
          video_path?: string
          youtube_id?: string | null
        }
        Relationships: [
          {
            foreignKeyName: "videos_song_id_fkey"
            columns: ["song_id"]
            isOneToOne: false
            referencedRelation: "songs"
            referencedColumns: ["id"]
          },
        ]
      }
    }
    Views: {
      [_ in never]: never
    }
    Functions: {
      has_role: {
        Args: {
          _role: Database["public"]["Enums"]["app_role"]
          _user_id: string
        }
        Returns: boolean
      }
    }
    Enums: {
      app_role: "admin" | "viewer"
    }
    CompositeTypes: {
      [_ in never]: never
    }
  }
}

type DatabaseWithoutInternals = Omit<Database, "__InternalSupabase">

type DefaultSchema = DatabaseWithoutInternals[Extract<keyof Database, "public">]

export type Tables<
  DefaultSchemaTableNameOrOptions extends
    | keyof (DefaultSchema["Tables"] & DefaultSchema["Views"])
    | { schema: keyof DatabaseWithoutInternals },
  TableName extends DefaultSchemaTableNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof (DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"] &
        DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Views"])
    : never = never,
> = DefaultSchemaTableNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? (DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"] &
      DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Views"])[TableName] extends {
      Row: infer R
    }
    ? R
    : never
  : DefaultSchemaTableNameOrOptions extends keyof (DefaultSchema["Tables"] &
        DefaultSchema["Views"])
    ? (DefaultSchema["Tables"] &
        DefaultSchema["Views"])[DefaultSchemaTableNameOrOptions] extends {
        Row: infer R
      }
      ? R
      : never
    : never

export type TablesInsert<
  DefaultSchemaTableNameOrOptions extends
    | keyof DefaultSchema["Tables"]
    | { schema: keyof DatabaseWithoutInternals },
  TableName extends DefaultSchemaTableNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"]
    : never = never,
> = DefaultSchemaTableNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"][TableName] extends {
      Insert: infer I
    }
    ? I
    : never
  : DefaultSchemaTableNameOrOptions extends keyof DefaultSchema["Tables"]
    ? DefaultSchema["Tables"][DefaultSchemaTableNameOrOptions] extends {
        Insert: infer I
      }
      ? I
      : never
    : never

export type TablesUpdate<
  DefaultSchemaTableNameOrOptions extends
    | keyof DefaultSchema["Tables"]
    | { schema: keyof DatabaseWithoutInternals },
  TableName extends DefaultSchemaTableNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"]
    : never = never,
> = DefaultSchemaTableNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"][TableName] extends {
      Update: infer U
    }
    ? U
    : never
  : DefaultSchemaTableNameOrOptions extends keyof DefaultSchema["Tables"]
    ? DefaultSchema["Tables"][DefaultSchemaTableNameOrOptions] extends {
        Update: infer U
      }
      ? U
      : never
    : never

export type Enums<
  DefaultSchemaEnumNameOrOptions extends
    | keyof DefaultSchema["Enums"]
    | { schema: keyof DatabaseWithoutInternals },
  EnumName extends DefaultSchemaEnumNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[DefaultSchemaEnumNameOrOptions["schema"]]["Enums"]
    : never = never,
> = DefaultSchemaEnumNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? DatabaseWithoutInternals[DefaultSchemaEnumNameOrOptions["schema"]]["Enums"][EnumName]
  : DefaultSchemaEnumNameOrOptions extends keyof DefaultSchema["Enums"]
    ? DefaultSchema["Enums"][DefaultSchemaEnumNameOrOptions]
    : never

export type CompositeTypes<
  PublicCompositeTypeNameOrOptions extends
    | keyof DefaultSchema["CompositeTypes"]
    | { schema: keyof DatabaseWithoutInternals },
  CompositeTypeName extends PublicCompositeTypeNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[PublicCompositeTypeNameOrOptions["schema"]]["CompositeTypes"]
    : never = never,
> = PublicCompositeTypeNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? DatabaseWithoutInternals[PublicCompositeTypeNameOrOptions["schema"]]["CompositeTypes"][CompositeTypeName]
  : PublicCompositeTypeNameOrOptions extends keyof DefaultSchema["CompositeTypes"]
    ? DefaultSchema["CompositeTypes"][PublicCompositeTypeNameOrOptions]
    : never

export const Constants = {
  public: {
    Enums: {
      app_role: ["admin", "viewer"],
    },
  },
} as const
