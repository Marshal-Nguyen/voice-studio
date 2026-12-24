import { zodResolver } from '@hookform/resolvers/zod';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import {
  CheckCircle2,
  Clock,
  Edit2,
  Film,
  Link2,
  Loader2,
  Mic,
  Monitor,
  Music,
  Sparkles,
  Upload,
  Volume2,
  X,
} from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { useForm } from 'react-hook-form';
import { useTranslation } from 'react-i18next';
import * as z from 'zod';
import { EffectsChainEditor } from '@/components/Effects/EffectsChainEditor';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import {
  Form,
  FormControl,
  FormDescription,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form';
import { Input } from '@/components/ui/input';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Textarea } from '@/components/ui/textarea';
import { useToast } from '@/components/ui/use-toast';
import { apiClient } from '@/lib/api/client';
import type { EffectConfig, PresetVoice, VoiceType } from '@/lib/api/types';
import { ttsModelName } from '@/lib/constants/engines';
import { LANGUAGE_CODES, LANGUAGE_OPTIONS, type LanguageCode } from '@/lib/constants/languages';
import { useAudioPlayer } from '@/lib/hooks/useAudioPlayer';
import { useAudioRecording } from '@/lib/hooks/useAudioRecording';
import {
  useAddSample,
  useCreateProfile,
  useDeleteAvatar,
  useDeleteProfile,
  useProfile,
  useUpdateProfile,
  useUploadAvatar,
} from '@/lib/hooks/useProfiles';
import { useSystemAudioCapture } from '@/lib/hooks/useSystemAudioCapture';
import { useTranscription } from '@/lib/hooks/useTranscription';
import { useUnavailableEngines } from '@/lib/hooks/useUnavailableEngines';
import { convertToWav, getAudioDuration } from '@/lib/utils/audio';
import {
  formatClipSeconds,
  isReferenceAudioTooLong,
  MAX_REFERENCE_AUDIO_SECONDS,
  REFERENCE_AUDIO_RECORDING_LIMIT_SECONDS,
} from '@/lib/utils/referenceAudio';
import { usePlatform } from '@/platform/PlatformContext';
import { useServerStore } from '@/stores/serverStore';
import { type ProfileFormDraft, useUIStore } from '@/stores/uiStore';
import { AudioSampleRecording } from './AudioSampleRecording';
import { AudioSampleSystem } from './AudioSampleSystem';
import { AudioSampleUpload } from './AudioSampleUpload';
import { SampleList } from './SampleList';
import { DesignDetailsSummary, DesignStartingPointChips } from './VoiceDesignStarters';

const MAX_DESIGN_PROMPT_LENGTH = 500;
/** Engines that can't be a default for a sample-based (cloned) profile. */
const PRESET_ONLY_ENGINES = new Set(['kokoro', 'qwen_custom_voice', 'qwen_voice_design', 'mimvox']);
/** The engine a designed profile is created against. */
const DESIGN_ENGINE = 'qwen_voice_design';
const DEFAULT_ENGINE_OPTIONS = [
  { value: 'qwen', label: 'Qwen3-TTS' },
  { value: 'qwen_custom_voice', label: 'Qwen CustomVoice' },
  { value: 'qwen_voice_design', label: 'Qwen VoiceDesign' },
  { value: 'luxtts', label: 'LuxTTS' },
  { value: 'chatterbox', label: 'Chatterbox' },
  { value: 'chatterbox_turbo', label: 'Chatterbox Turbo' },
  { value: 'tada', label: 'TADA' },
  { value: 'kokoro', label: 'Kokoro 82M' },
  { value: 'omnivoice', label: 'OmniVoice (non-commercial)' },
  { value: 'mimvox', label: 'Mimvox Engine (70 langs + RVC)' },
] as const;

/**
 * Size variants a profile can pin per engine. Model names come from
 * ttsModelName so the download status matches /models/status exactly.
 */
const ENGINE_MODEL_VARIANTS: Record<string, ReadonlyArray<{ value: string; label: string }>> = {
  qwen: [
    { value: '0.6B', label: 'Qwen TTS 0.6B' },
    { value: '1.7B', label: 'Qwen TTS 1.7B' },
  ],
  qwen_custom_voice: [
    { value: '0.6B', label: 'Qwen CustomVoice 0.6B' },
    { value: '1.7B', label: 'Qwen CustomVoice 1.7B' },
  ],
  tada: [
    { value: '1B', label: 'TADA 1B' },
    { value: '3B', label: 'TADA 3B' },
  ],
};

function makeProfileSchema(t: (key: string) => string) {
  const baseProfileSchema = z.object({
    name: z.string().min(1, t('profileForm.validation.nameRequired')).max(100),
    description: z.string().max(500).optional(),
    language: z.enum(LANGUAGE_CODES as [LanguageCode, ...LanguageCode[]]),
    personality: z.string().max(2000).optional(),
    sampleFile: z.instanceof(File).optional(),
    referenceText: z.string().max(1000).optional(),
    avatarFile: z.instanceof(File).optional(),
  });

  return baseProfileSchema.refine(
    (data) => {
      if (data.sampleFile && (!data.referenceText || data.referenceText.trim().length === 0)) {
        return false;
      }
      return true;
    },
    {
      message: t('profileForm.validation.referenceRequired'),
      path: ['referenceText'],
    },
  );
}

type ProfileFormValues = {
  name: string;
  description?: string;
  language: LanguageCode;
  personality?: string;
  sampleFile?: File;
  referenceText?: string;
  avatarFile?: File;
};

// Helper to convert File to base64
async function fileToBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result as string);
    reader.onerror = reject;
    reader.readAsDataURL(file);
  });
}

// Helper to convert base64 to File
function base64ToFile(base64: string, fileName: string, fileType: string): File {
  const arr = base64.split(',');
  const bstr = atob(arr[1]);
  let n = bstr.length;
  const u8arr = new Uint8Array(n);
  while (n--) {
    u8arr[n] = bstr.charCodeAt(n);
  }
  return new File([u8arr], fileName, { type: fileType });
}

export function ProfileForm() {
  const { t, i18n } = useTranslation();
  const platform = usePlatform();
  const open = useUIStore((state) => state.profileDialogOpen);
  const setOpen = useUIStore((state) => state.setProfileDialogOpen);
  const editingProfileId = useUIStore((state) => state.editingProfileId);
  const setEditingProfileId = useUIStore((state) => state.setEditingProfileId);
  const profileFormDraft = useUIStore((state) => state.profileFormDraft);
  const setProfileFormDraft = useUIStore((state) => state.setProfileFormDraft);
  const { data: editingProfile } = useProfile(editingProfileId || '');
  const createProfile = useCreateProfile();
  const updateProfile = useUpdateProfile();
  const addSample = useAddSample();
  const deleteProfile = useDeleteProfile();
  const uploadAvatar = useUploadAvatar();
  const deleteAvatar = useDeleteAvatar();
  const transcribe = useTranscription();
  const { toast } = useToast();
  const queryClient = useQueryClient();
  const setSelectedProfileId = useUIStore((state) => state.setSelectedProfileId);
  const setSelectedEngine = useUIStore((state) => state.setSelectedEngine);
  const [voiceSource, setVoiceSource] = useState<'clone' | 'builtin' | 'design' | 'media_url'>('clone');
  const [designPrompt, setDesignPrompt] = useState<string>('');
  const [mediaUrlsText, setMediaUrlsText] = useState<string>('');
  const [mediaStartTime, setMediaStartTime] = useState<string>('');
  const [mediaEndTime, setMediaEndTime] = useState<string>('');
  const [mediaFiles, setMediaFiles] = useState<File[]>([]);
  const [isCloningMedia, setIsCloningMedia] = useState<boolean>(false);
  const [clonedPreview, setClonedPreview] = useState<{
    voiceId: string;
    profileName: string;
    ts: number;
    startS?: number;
    endS?: number;
    durationS?: number;
    contrastDb?: number;
    medianF0Hz?: number;
    exactTrim?: boolean;
  } | null>(null);
  const [editRefVersion, setEditRefVersion] = useState<number>(Date.now());
  const mediaFileInputRef = useRef<HTMLInputElement>(null);
  const [sampleMode, setSampleMode] = useState<'upload' | 'record' | 'system'>('record');
  const [audioDuration, setAudioDuration] = useState<number | null>(null);
  const [isValidatingAudio, setIsValidatingAudio] = useState(false);
  const [avatarPreview, setAvatarPreview] = useState<string | null>(null);
  const [selectedPresetEngine, setSelectedPresetEngine] = useState<string>('kokoro');
  const [selectedPresetVoiceId, setSelectedPresetVoiceId] = useState<string>('');
  const avatarInputRef = useRef<HTMLInputElement>(null);
  const { isPlaying, playPause, cleanup: cleanupAudio } = useAudioPlayer();
  const isCreating = !editingProfileId;
  const serverUrl = useServerStore((state) => state.serverUrl);
  const [profileEffectsChain, setProfileEffectsChain] = useState<EffectConfig[]>([]);
  const [effectsDirty, setEffectsDirty] = useState(false);
  const [defaultEngine, setDefaultEngine] = useState<string>('');
  const [defaultModelSize, setDefaultModelSize] = useState<string>('');

  const { data: modelStatusData } = useQuery({
    queryKey: ['modelStatus'],
    queryFn: () => apiClient.getModelStatus(),
    enabled: open,
    staleTime: 10_000,
  });

  const editingMimvoxVoiceId =
    editingProfile?.voice_type === 'preset' && editingProfile?.preset_engine === 'mimvox'
      ? editingProfile.preset_voice_id ?? null
      : null;

  const { data: mimvoxRefInfo, refetch: refetchMimvoxRefInfo } = useQuery({
    queryKey: ['mimvoxReferenceInfo', editingMimvoxVoiceId, editRefVersion],
    queryFn: () => apiClient.getMimvoxReferenceInfo(editingMimvoxVoiceId!),
    enabled: Boolean(open && editingMimvoxVoiceId),
    staleTime: 0,
  });

  const activeVariants = defaultEngine ? ENGINE_MODEL_VARIANTS[defaultEngine] : undefined;
  const modelDownloadedMap = new Map(
    (modelStatusData?.models ?? []).map((m) => [m.model_name, m.downloaded]),
  );
  const isVariantDownloaded = (engine: string, size: string) =>
    modelDownloadedMap.get(ttsModelName(engine, size));

  const form = useForm<ProfileFormValues>({
    resolver: zodResolver(makeProfileSchema(t)),
    defaultValues: {
      name: '',
      description: '',
      language: 'en',
      personality: '',
      sampleFile: undefined,
      referenceText: '',
      avatarFile: undefined,
    },
  });

  const selectedFile = form.watch('sampleFile');
  const selectedAvatarFile = form.watch('avatarFile');

  // Validate audio duration when file is selected
  useEffect(() => {
    if (selectedFile && selectedFile instanceof File) {
      setIsValidatingAudio(true);
      getAudioDuration(selectedFile as File & { recordedDuration?: number })
        .then((duration) => {
          setAudioDuration(duration);
          if (isReferenceAudioTooLong(duration)) {
            form.setError('sampleFile', {
              type: 'manual',
              message: t('profileForm.validation.audioTooLong', {
                duration: formatClipSeconds(duration, i18n.language),
                max: formatClipSeconds(MAX_REFERENCE_AUDIO_SECONDS, i18n.language),
              }),
            });
          } else {
            form.clearErrors('sampleFile');
          }
        })
        .catch((error) => {
          console.error('Failed to get audio duration:', error);
          setAudioDuration(null);
          const isRecordedFile =
            selectedFile.name.startsWith('recording-') ||
            selectedFile.name.startsWith('system-audio-');
          if (!isRecordedFile) {
            form.setError('sampleFile', {
              type: 'manual',
              message: t('profileForm.validation.audioFailed'),
            });
          } else {
            // Clear any existing errors for recorded files
            form.clearErrors('sampleFile');
          }
        })
        .finally(() => {
          setIsValidatingAudio(false);
        });
    } else {
      setAudioDuration(null);
      form.clearErrors('sampleFile');
    }
  }, [selectedFile, form, t, i18n.language]);

  const {
    isRecording,
    duration,
    error: recordingError,
    startRecording,
    stopRecording,
    cancelRecording,
  } = useAudioRecording({
    maxDurationSeconds: REFERENCE_AUDIO_RECORDING_LIMIT_SECONDS,
    onRecordingComplete: (blob, recordedDuration) => {
      const file = new File([blob], `recording-${Date.now()}.webm`, {
        type: blob.type || 'audio/webm',
      }) as File & { recordedDuration?: number };
      // Store the actual recorded duration to bypass metadata reading issues on Windows
      if (recordedDuration !== undefined) {
        file.recordedDuration = recordedDuration;
      }
      form.setValue('sampleFile', file, { shouldValidate: true });
      toast({
        title: t('profileForm.toast.recordingComplete'),
        description: t('profileForm.toast.recordingCompleteDescription'),
      });
    },
  });

  const {
    isRecording: isSystemRecording,
    duration: systemDuration,
    error: systemRecordingError,
    isSupported: isSystemAudioSupported,
    startRecording: startSystemRecording,
    stopRecording: stopSystemRecording,
    cancelRecording: cancelSystemRecording,
  } = useSystemAudioCapture({
    maxDurationSeconds: REFERENCE_AUDIO_RECORDING_LIMIT_SECONDS,
    onRecordingComplete: (blob, recordedDuration) => {
      const file = new File([blob], `system-audio-${Date.now()}.wav`, {
        type: blob.type || 'audio/wav',
      }) as File & { recordedDuration?: number };
      // Store the actual recorded duration to bypass metadata reading issues on Windows
      if (recordedDuration !== undefined) {
        file.recordedDuration = recordedDuration;
      }
      form.setValue('sampleFile', file, { shouldValidate: true });
      toast({
        title: t('profileForm.toast.systemAudioCaptured'),
        description: t('profileForm.toast.systemAudioCapturedDescription'),
      });
    },
  });

  // Fetch available preset voices for the selected engine
  const presetEngineToQuery = isCreating
    ? selectedPresetEngine
    : (editingProfile?.preset_engine ?? '');
  const { data: presetVoicesData } = useQuery({
    queryKey: ['presetVoices', presetEngineToQuery],
    queryFn: () => apiClient.listPresetVoices(presetEngineToQuery),
    enabled:
      !!presetEngineToQuery &&
      ((voiceSource === 'builtin' && isCreating) ||
        (!isCreating && editingProfile?.voice_type === 'preset')),
  });
  const presetVoices = presetVoicesData?.voices ?? [];
  const isSampleBasedProfile = isCreating
    ? voiceSource === 'clone'
    : editingProfile?.voice_type !== 'preset' && editingProfile?.voice_type !== 'designed';
  const availableDefaultEngines = DEFAULT_ENGINE_OPTIONS.filter(
    (option) => !isSampleBasedProfile || !PRESET_ONLY_ENGINES.has(option.value),
  );
  const unavailableEngines = useUnavailableEngines();

  // Show recording errors
  useEffect(() => {
    if (recordingError) {
      toast({
        title: t('profileForm.toast.recordingError'),
        description: recordingError,
        variant: 'destructive',
      });
    }
  }, [recordingError, toast, t]);

  useEffect(() => {
    if (systemRecordingError) {
      toast({
        title: t('profileForm.toast.systemAudioError'),
        description: systemRecordingError,
        variant: 'destructive',
      });
    }
  }, [systemRecordingError, toast, t]);

  // Handle avatar preview
  useEffect(() => {
    if (selectedAvatarFile instanceof File) {
      const url = URL.createObjectURL(selectedAvatarFile);
      setAvatarPreview(url);
      return () => URL.revokeObjectURL(url);
    } else if (editingProfile?.avatar_path) {
      setAvatarPreview(`${serverUrl}/profiles/${editingProfile.id}/avatar`);
    } else {
      setAvatarPreview(null);
    }
  }, [selectedAvatarFile, editingProfile, serverUrl]);

  // Restore form state from draft or editing profile
  useEffect(() => {
    if (editingProfile) {
      form.reset({
        name: editingProfile.name,
        description: editingProfile.description || '',
        language: editingProfile.language as LanguageCode,
        personality: editingProfile.personality || '',
        sampleFile: undefined,
        referenceText: undefined,
        avatarFile: undefined,
      });
      setProfileEffectsChain(editingProfile.effects_chain ?? []);
      setEffectsDirty(false);
      setDefaultEngine(editingProfile.default_engine ?? '');
      setDefaultModelSize(editingProfile.default_model_size ?? '');
      setDesignPrompt(editingProfile.design_prompt ?? '');
    } else if (profileFormDraft && open) {
      // Restore from draft when opening in create mode
      form.reset({
        name: profileFormDraft.name,
        description: profileFormDraft.description,
        language: profileFormDraft.language as LanguageCode,
        personality: profileFormDraft.personality || '',
        referenceText: profileFormDraft.referenceText,
        sampleFile: undefined,
        avatarFile: undefined,
      });
      setSampleMode(profileFormDraft.sampleMode);
      // Reopen in the mode the draft was written in, otherwise a designed
      // draft comes back as a clone with its description dropped.
      setVoiceSource(profileFormDraft.voiceSource ?? 'clone');
      setDesignPrompt(profileFormDraft.designPrompt ?? '');
      setDefaultEngine(profileFormDraft.defaultEngine ?? '');
      setDefaultModelSize(profileFormDraft.defaultModelSize ?? '');
      // Restore the file if we have it saved
      if (
        profileFormDraft.sampleFileData &&
        profileFormDraft.sampleFileName &&
        profileFormDraft.sampleFileType
      ) {
        const file = base64ToFile(
          profileFormDraft.sampleFileData,
          profileFormDraft.sampleFileName,
          profileFormDraft.sampleFileType,
        );
        form.setValue('sampleFile', file);
      }
    } else if (!open) {
      // Only reset to defaults when modal is closed and no draft
      form.reset({
        name: '',
        description: '',
        language: 'en',
        personality: '',
        sampleFile: undefined,
        referenceText: undefined,
        avatarFile: undefined,
      });
      setSampleMode('record');
      setAvatarPreview(null);
      setDesignPrompt('');
      if (!profileFormDraft) {
        setDefaultEngine('');
        setDefaultModelSize('');
      }
    }
  }, [editingProfile, profileFormDraft, open, form]);

  // The command palette opens this dialog straight into describe-a-voice.
  const initialSource = useUIStore((state) => state.profileFormInitialSource);
  const setInitialSource = useUIStore((state) => state.setProfileFormInitialSource);
  useEffect(() => {
    if (!open || !initialSource) return;
    if (!editingProfileId) setVoiceSource(initialSource);
    setInitialSource(null);
  }, [open, initialSource, editingProfileId, setInitialSource]);

  useEffect(() => {
    if (
      defaultEngine &&
      !availableDefaultEngines.some((option) => option.value === defaultEngine)
    ) {
      setDefaultEngine('');
    }
  }, [availableDefaultEngines, defaultEngine]);

  useEffect(() => {
    if (!selectedPresetVoiceId) {
      return;
    }

    if (!presetVoices.some((voice: PresetVoice) => voice.voice_id === selectedPresetVoiceId)) {
      setSelectedPresetVoiceId('');
    }
  }, [presetVoices, selectedPresetVoiceId]);
  async function handleTranscribe() {
    const file = form.getValues('sampleFile');
    if (!file) {
      toast({
        title: t('profileForm.toast.noFile'),
        description: t('profileForm.toast.noFileDescription'),
        variant: 'destructive',
      });
      return;
    }

    try {
      const language = form.getValues('language');
      const result = await transcribe.mutateAsync({ file, language });

      form.setValue('referenceText', result.text, { shouldValidate: true });
    } catch (error) {
      toast({
        title: t('profileForm.toast.transcribeFailed'),
        description:
          error instanceof Error ? error.message : t('profileForm.toast.transcribeFailedFallback'),
        variant: 'destructive',
      });
    }
  }

  function handleCancelRecording() {
    if (sampleMode === 'record') {
      cancelRecording();
    } else if (sampleMode === 'system') {
      cancelSystemRecording();
    }
    form.resetField('sampleFile');
    cleanupAudio();
  }

  function handlePlayPause() {
    const file = form.getValues('sampleFile');
    playPause(file);
  }

  function handleAvatarFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (file) {
      if (!file.type.startsWith('image/')) {
        toast({
          title: t('profileForm.toast.invalidFile'),
          description: t('profileForm.toast.invalidImageFormat'),
          variant: 'destructive',
        });
        return;
      }
      if (file.size > 5 * 1024 * 1024) {
        toast({
          title: t('profileForm.toast.fileTooLarge'),
          description: t('profileForm.toast.imageTooLargeDescription'),
          variant: 'destructive',
        });
        return;
      }
      form.setValue('avatarFile', file);
    }
  }

  async function handleRemoveAvatar() {
    if (editingProfileId && editingProfile?.avatar_path) {
      try {
        await deleteAvatar.mutateAsync(editingProfileId);
        toast({
          title: t('profileForm.toast.avatarRemoved'),
          description: t('profileForm.toast.avatarRemovedDescription'),
        });
      } catch (error) {
        toast({
          title: t('profileForm.toast.avatarRemoveFailed'),
          description: error instanceof Error ? error.message : t('common.unknownError'),
          variant: 'destructive',
        });
      }
    }
    form.setValue('avatarFile', undefined);
    setAvatarPreview(null);
    if (avatarInputRef.current) {
      avatarInputRef.current.value = '';
    }
  }

  async function onSubmit(data: ProfileFormValues) {
    try {
      if (editingProfileId) {
        const isDesigned = editingProfile?.voice_type === 'designed';
        const trimmedDesign = designPrompt.trim();
        if (isDesigned && !trimmedDesign) {
          toast({
            title: t('profileForm.toast.noDesignPrompt'),
            description: t('profileForm.toast.noDesignPromptDescription'),
            variant: 'destructive',
          });
          return;
        }

        // Editing: update profile
        await updateProfile.mutateAsync({
          profileId: editingProfileId,
          data: {
            name: data.name,
            description: data.description,
            language: data.language,
            default_engine: defaultEngine || '',
            default_model_size: defaultEngine && activeVariants ? defaultModelSize || '' : '',
            personality: data.personality?.trim() ? data.personality.trim() : undefined,
            ...(isDesigned && { design_prompt: trimmedDesign }),
          },
        });

        // Handle avatar upload/update if file changed
        if (data.avatarFile) {
          try {
            await uploadAvatar.mutateAsync({
              profileId: editingProfileId,
              file: data.avatarFile,
            });
          } catch (avatarError) {
            toast({
              title: t('profileForm.toast.avatarUploadFailed'),
              description:
                avatarError instanceof Error
                  ? avatarError.message
                  : t('profileForm.toast.avatarUploadFailedFallback'),
              variant: 'destructive',
            });
          }
        }

        // Save effects chain if changed
        if (effectsDirty) {
          try {
            await apiClient.updateProfileEffects(
              editingProfileId,
              profileEffectsChain.length > 0 ? profileEffectsChain : null,
            );
          } catch (fxError) {
            toast({
              title: t('profileForm.toast.effectsUpdateFailed'),
              description:
                fxError instanceof Error
                  ? fxError.message
                  : t('profileForm.toast.effectsUpdateFailedFallback'),
              variant: 'destructive',
            });
            return;
          }
        }

        toast({
          title: t('profileForm.toast.voiceUpdated'),
          description: t('profileForm.toast.voiceUpdatedDescription', { name: data.name }),
        });
      } else if (voiceSource === 'builtin') {
        // Creating preset profile from built-in voice
        if (!selectedPresetVoiceId) {
          toast({
            title: t('profileForm.toast.noVoiceSelected'),
            description: t('profileForm.toast.noVoiceSelectedDescription'),
            variant: 'destructive',
          });
          return;
        }

        const profile = await createProfile.mutateAsync({
          name: data.name,
          description: data.description,
          language: data.language,
          voice_type: 'preset' as VoiceType,
          preset_engine: selectedPresetEngine,
          preset_voice_id: selectedPresetVoiceId,
          default_engine: selectedPresetEngine,
          personality: data.personality?.trim() ? data.personality.trim() : undefined,
        });

        // Handle avatar upload if provided
        if (data.avatarFile) {
          try {
            await uploadAvatar.mutateAsync({
              profileId: profile.id,
              file: data.avatarFile,
            });
          } catch (avatarError) {
            toast({
              title: t('profileForm.toast.avatarUploadFailed'),
              description:
                avatarError instanceof Error
                  ? avatarError.message
                  : t('profileForm.toast.avatarUploadFailedFallback'),
              variant: 'destructive',
            });
          }
        }

        toast({
          title: t('profileForm.toast.profileCreated'),
          description: t('profileForm.toast.profileCreatedBuiltin', { name: data.name }),
        });
      } else if (voiceSource === 'design') {
        // Creating a designed profile from a written voice description
        const trimmedDesign = designPrompt.trim();
        if (!trimmedDesign) {
          toast({
            title: t('profileForm.toast.noDesignPrompt'),
            description: t('profileForm.toast.noDesignPromptDescription'),
            variant: 'destructive',
          });
          return;
        }

        const profile = await createProfile.mutateAsync({
          name: data.name,
          description: data.description,
          language: data.language,
          voice_type: 'designed' as VoiceType,
          design_prompt: trimmedDesign,
          default_engine: DESIGN_ENGINE,
          personality: data.personality?.trim() ? data.personality.trim() : undefined,
        });

        // Handle avatar upload if provided
        if (data.avatarFile) {
          try {
            await uploadAvatar.mutateAsync({
              profileId: profile.id,
              file: data.avatarFile,
            });
          } catch (avatarError) {
            toast({
              title: t('profileForm.toast.avatarUploadFailed'),
              description:
                avatarError instanceof Error
                  ? avatarError.message
                  : t('profileForm.toast.avatarUploadFailedFallback'),
              variant: 'destructive',
            });
          }
        }

        toast({
          title: t('profileForm.toast.profileCreated'),
          description: t('profileForm.toast.profileCreatedDesigned', { name: data.name }),
        });
      } else if (voiceSource === 'media_url') {
        const trimmedUrls = mediaUrlsText.trim();
        if (!trimmedUrls && mediaFiles.length === 0) {
          toast({
            title: 'Thiếu nguồn video/âm thanh',
            description: 'Hãy dán ít nhất 1 link (YouTube, TikTok, Facebook…) hoặc chọn file video/audio trên máy.',
            variant: 'destructive',
          });
          return;
        }
        setIsCloningMedia(true);
        try {
          const res = await apiClient.cloneMimvoxFromMedia({
            name: data.name,
            language: data.language,
            urls: trimmedUrls,
            startTime: mediaStartTime,
            endTime: mediaEndTime,
            files: mediaFiles,
          });
          await queryClient.invalidateQueries({ queryKey: ['profiles'] });
          if (res.profile_id) {
            setSelectedProfileId(res.profile_id);
            setSelectedEngine('mimvox');
          }
          const refInfo = res.raw_reference;
          const extraWarn =
            res.failed_sources.length > 0
              ? ` (${res.failed_sources.length} nguồn bỏ qua: ${res.failed_sources[0].reason})`
              : '';
          setClonedPreview({
            voiceId: res.voice_id,
            profileName: res.profile_name,
            ts: Date.now(),
            startS: refInfo?.start_s,
            endS: refInfo?.end_s,
            durationS: refInfo?.duration_s,
            contrastDb: refInfo?.contrast_db,
            medianF0Hz: refInfo?.median_f0_hz,
            exactTrim: refInfo?.exact_trim,
          });
          toast({
            title: `Đã tạo giọng "${res.profile_name}"`,
            description: refInfo?.duration_s
              ? `Hãy nghe thử mẫu RAW ${refInfo.duration_s}s (${refInfo.contrast_db ?? '?'} dB, F0 ${refInfo.median_f0_hz ?? '?'} Hz) ngay bên dưới để kiểm tra đúng giọng chưa.${extraWarn}`
              : `Đã nhập ${res.ingested_parts} nguồn (${res.total_seconds}s).${extraWarn}`,
          });
          return;
        } finally {
          setIsCloningMedia(false);
        }
      } else {
        // Creating cloned profile: require sample file and reference text
        const sampleFile = form.getValues('sampleFile');
        const referenceText = form.getValues('referenceText');

        if (!sampleFile) {
          form.setError('sampleFile', {
            type: 'manual',
            message: t('profileForm.validation.sampleRequired'),
          });
          toast({
            title: t('profileForm.toast.sampleRequired'),
            description: t('profileForm.toast.sampleRequiredDescription'),
            variant: 'destructive',
          });
          return;
        }

        if (!referenceText || referenceText.trim().length === 0) {
          form.setError('referenceText', {
            type: 'manual',
            message: t('profileForm.validation.referenceTextRequired'),
          });
          toast({
            title: t('profileForm.toast.referenceTextRequired'),
            description: t('profileForm.toast.referenceTextRequiredDescription'),
            variant: 'destructive',
          });
          return;
        }

        try {
          const duration = await getAudioDuration(sampleFile);
          if (isReferenceAudioTooLong(duration)) {
            form.setError('sampleFile', {
              type: 'manual',
              message: t('profileForm.validation.audioTooLong', {
                duration: formatClipSeconds(duration, i18n.language),
                max: formatClipSeconds(MAX_REFERENCE_AUDIO_SECONDS, i18n.language),
              }),
            });
            toast({
              title: t('profileForm.toast.invalidAudio'),
              description: t('profileForm.toast.invalidAudioDescription', {
                duration: formatClipSeconds(duration, i18n.language),
                max: formatClipSeconds(MAX_REFERENCE_AUDIO_SECONDS, i18n.language),
              }),
              variant: 'destructive',
            });
            return;
          }
        } catch (error) {
          form.setError('sampleFile', {
            type: 'manual',
            message: t('profileForm.validation.audioFailed'),
          });
          toast({
            title: t('profileForm.toast.validationError'),
            description:
              error instanceof Error ? error.message : t('profileForm.validation.audioFailed'),
            variant: 'destructive',
          });
          return;
        }

        // Creating: create profile, then add sample
        const profile = await createProfile.mutateAsync({
          name: data.name,
          description: data.description,
          language: data.language,
          default_engine: defaultEngine || undefined,
          default_model_size:
            defaultEngine && activeVariants && defaultModelSize ? defaultModelSize : undefined,
          personality: data.personality?.trim() ? data.personality.trim() : undefined,
        });

        // Convert non-WAV uploads to WAV so the backend can always use soundfile.
        // Recorded audio is already WAV (from useAudioRecording's convertToWav call).
        let fileToUpload: File = sampleFile;
        if (!sampleFile.type.includes('wav') && !sampleFile.name.toLowerCase().endsWith('.wav')) {
          try {
            const wavBlob = await convertToWav(sampleFile);
            const wavName = sampleFile.name.replace(/\.[^.]+$/, '.wav');
            fileToUpload = new File([wavBlob], wavName, { type: 'audio/wav' });
          } catch {
            // If browser can't decode the format, send the original and let the backend try.
          }
        }

        try {
          await addSample.mutateAsync({
            profileId: profile.id,
            file: fileToUpload,
            referenceText: referenceText,
          });

          // Handle avatar upload if provided
          if (data.avatarFile) {
            try {
              await uploadAvatar.mutateAsync({
                profileId: profile.id,
                file: data.avatarFile,
              });
            } catch (avatarError) {
              toast({
                title: 'Avatar upload failed',
                description:
                  avatarError instanceof Error ? avatarError.message : 'Failed to upload avatar',
                variant: 'destructive',
              });
            }
          }

          toast({
            title: t('profileForm.toast.profileCreated'),
            description: t('profileForm.toast.profileCreatedSample', { name: data.name }),
          });
        } catch (sampleError) {
          let rollbackSucceeded = false;
          try {
            await deleteProfile.mutateAsync(profile.id);
            rollbackSucceeded = true;
          } catch (rollbackError) {
            toast({
              title: t('profileForm.toast.rollbackFailed'),
              description:
                rollbackError instanceof Error
                  ? rollbackError.message
                  : t('profileForm.toast.rollbackFailedDescription'),
              variant: 'destructive',
            });
          }

          const rollbackSuffix = rollbackSucceeded
            ? ` ${t('profileForm.toast.profileRolledBack')}`
            : '';
          toast({
            title: t('profileForm.toast.sampleFailed'),
            description:
              sampleError instanceof Error
                ? `${sampleError.message}${rollbackSuffix}`
                : rollbackSucceeded
                  ? t('profileForm.toast.sampleFailedRolledBack')
                  : t('profileForm.toast.sampleFailedDescription'),
            variant: 'destructive',
          });
          return;
        }
      }

      // Clear draft and reset form on success
      setProfileFormDraft(null);
      form.reset();
      setDesignPrompt('');
      setDefaultEngine('');
      setDefaultModelSize('');
      setEditingProfileId(null);
      setOpen(false);
    } catch (error) {
      toast({
        title: t('common.error'),
        description: error instanceof Error ? error.message : t('profileForm.toast.saveFailed'),
        variant: 'destructive',
      });
    }
  }

  async function handleOpenChange(newOpen: boolean) {
    if (!newOpen && isCreating) {
      // Save draft when closing the create modal
      const values = form.getValues();
      const hasContent =
        values.name ||
        values.description ||
        values.referenceText ||
        values.sampleFile ||
        designPrompt.trim();

      if (hasContent) {
        const draft: ProfileFormDraft = {
          name: values.name || '',
          description: values.description || '',
          language: values.language || 'en',
          personality: values.personality || '',
          referenceText: values.referenceText || '',
          sampleMode,
          voiceSource,
          designPrompt,
          defaultEngine,
          defaultModelSize,
        };

        // Save file as base64 if present
        if (values.sampleFile) {
          try {
            draft.sampleFileName = values.sampleFile.name;
            draft.sampleFileType = values.sampleFile.type;
            draft.sampleFileData = await fileToBase64(values.sampleFile);
          } catch {
            // If file conversion fails, just don't save the file
          }
        }

        setProfileFormDraft(draft);
      }
    }

    setOpen(newOpen);
    if (!newOpen) {
      setEditingProfileId(null);
      // Don't reset form here - let the effect handle it based on draft state
      if (isRecording) {
        cancelRecording();
      }
      if (isSystemRecording) {
        cancelSystemRecording();
      }
      cleanupAudio();
    }
  }

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent className="max-w-none w-screen h-screen left-0 top-0 translate-x-0 translate-y-0 rounded-none p-6 overflow-hidden">
        <div className="max-w-5xl h-[85vh] mx-auto my-auto w-full flex flex-col overflow-hidden">
          <DialogHeader>
            <DialogTitle className="text-2xl">
              {editingProfileId ? t('profileForm.editTitle') : t('profileForm.createTitle')}
            </DialogTitle>
            <DialogDescription>
              {editingProfileId
                ? t('profileForm.editDescription')
                : t('profileForm.createDescription')}
            </DialogDescription>
            {isCreating && profileFormDraft && (
              <div className="flex items-center gap-2 pt-2">
                <span className="text-xs text-muted-foreground">
                  {t('profileForm.draftRestored')}
                </span>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  className="h-6 px-2 text-xs text-muted-foreground"
                  onClick={() => {
                    setProfileFormDraft(null);
                    form.reset({
                      name: '',
                      description: '',
                      language: 'en',
                      personality: '',
                      sampleFile: undefined,
                      referenceText: '',
                      avatarFile: undefined,
                    });
                    setSampleMode('record');
                    setDesignPrompt('');
                  }}
                >
                  <X className="h-3 w-3 mr-1" />
                  {t('profileForm.discard')}
                </Button>
              </div>
            )}
          </DialogHeader>

          <Form {...form}>
            <form onSubmit={form.handleSubmit(onSubmit)} className="flex-1 min-h-0 flex flex-col">
              <div className="grid gap-6 grid-cols-2 flex-1 min-h-0 overflow-hidden">
                {/* Left column: Sample management */}
                <div className="space-y-4 border-r pr-6 overflow-y-auto min-h-0">
                  {isCreating ? (
                    <>
                      {/* Voice source selector */}
                      <div className="flex pt-4 pb-2">
                        <div className="inline-flex rounded-lg border border-border p-0.5 bg-muted/50">
                          <button
                            type="button"
                            onClick={() => setVoiceSource('clone')}
                            className={`inline-flex items-center gap-2 px-3 py-1.5 text-sm rounded-md transition-colors ${
                              voiceSource === 'clone'
                                ? 'bg-accent text-accent-foreground shadow-sm'
                                : 'text-muted-foreground hover:text-foreground'
                            }`}
                          >
                            <Mic className="h-3.5 w-3.5" />
                            {t('profileForm.source.clone')}
                          </button>
                          <button
                            type="button"
                            onClick={() => setVoiceSource('builtin')}
                            className={`inline-flex items-center gap-2 px-3 py-1.5 text-sm rounded-md transition-colors ${
                              voiceSource === 'builtin'
                                ? 'bg-accent text-accent-foreground shadow-sm'
                                : 'text-muted-foreground hover:text-foreground'
                            }`}
                          >
                            <Music className="h-3.5 w-3.5" />
                            {t('profileForm.source.builtin')}
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              setVoiceSource('media_url');
                              setDefaultEngine('mimvox');
                              if (form.getValues('language') === 'en') {
                                form.setValue('language', 'vi');
                              }
                            }}
                            className={`inline-flex items-center gap-2 px-3 py-1.5 text-sm rounded-md transition-colors ${
                              voiceSource === 'media_url'
                                ? 'bg-accent text-accent-foreground shadow-sm'
                                : 'text-muted-foreground hover:text-foreground'
                            }`}
                          >
                            <Link2 className="h-3.5 w-3.5" />
                            Video / Link
                          </button>
                          <button
                            type="button"
                            onClick={() => setVoiceSource('design')}
                            className={`inline-flex items-center gap-2 px-3 py-1.5 text-sm rounded-md transition-colors ${
                              voiceSource === 'design'
                                ? 'bg-accent text-accent-foreground shadow-sm'
                                : 'text-muted-foreground hover:text-foreground'
                            }`}
                          >
                            <Sparkles className="h-3.5 w-3.5" />
                            {t('profileForm.source.design')}
                          </button>
                        </div>
                      </div>

                      {voiceSource === 'media_url' ? (
                        <div className="space-y-4">
                          <FormDescription>
                            Dán 1 hoặc nhiều link video/audio công khai (YouTube, TikTok, Facebook Watch/Reels,
                            Instagram Reels, X, SoundCloud…) hoặc chọn file video trên máy. Hệ thống sẽ tự tải luồng
                            tiếng, lọc bỏ nhạc nền và cắt đúng đoạn giọng RAW 10 giây sạch nhất.
                          </FormDescription>

                          <FormItem>
                            <FormLabel className="flex items-center gap-1.5">
                              <Link2 className="h-3.5 w-3.5" />
                              Link video / audio (mỗi link 1 dòng, tối đa 10 link)
                            </FormLabel>
                            <FormControl>
                              <Textarea
                                value={mediaUrlsText}
                                onChange={(e) => setMediaUrlsText(e.target.value)}
                                placeholder={
                                  'https://www.youtube.com/watch?v=...\nhttps://www.tiktok.com/@user/video/...\nhttps://www.facebook.com/reel/...'
                                }
                                rows={5}
                                className="font-mono text-xs resize-none"
                                disabled={isCloningMedia}
                              />
                            </FormControl>
                          </FormItem>

                          <FormItem>
                            <FormLabel className="flex items-center gap-1.5">
                              <Film className="h-3.5 w-3.5" />
                              Hoặc chọn file video / audio trên máy (tùy chọn)
                            </FormLabel>
                            <input
                              ref={mediaFileInputRef}
                              type="file"
                              accept="video/*,audio/*,.mp4,.mov,.mkv,.webm,.m4a,.mp3,.wav,.flac"
                              multiple
                              className="hidden"
                              onChange={(e) => {
                                const picked = Array.from(e.target.files ?? []);
                                if (picked.length > 0) {
                                  setMediaFiles((prev) => [...prev, ...picked].slice(0, 10));
                                }
                                e.target.value = '';
                              }}
                            />
                            <div className="flex items-center gap-2">
                              <Button
                                type="button"
                                variant="outline"
                                size="sm"
                                disabled={isCloningMedia}
                                onClick={() => mediaFileInputRef.current?.click()}
                              >
                                <Upload className="h-3.5 w-3.5 mr-1.5" />
                                Chọn video / audio
                              </Button>
                              {mediaFiles.length > 0 && (
                                <span className="text-xs text-muted-foreground">
                                  Đã chọn {mediaFiles.length} file
                                </span>
                              )}
                            </div>
                            {mediaFiles.length > 0 && (
                              <div className="flex flex-wrap gap-1.5 pt-1">
                                {mediaFiles.map((f, i) => (
                                  <Badge
                                    key={`${f.name}-${i}`}
                                    variant="secondary"
                                    className="flex items-center gap-1 text-xs max-w-[220px]"
                                  >
                                    <span className="truncate">{f.name}</span>
                                    <button
                                      type="button"
                                      className="hover:text-destructive"
                                      onClick={() =>
                                        setMediaFiles((prev) => prev.filter((_, idx) => idx !== i))
                                      }
                                    >
                                      <X className="h-3 w-3" />
                                    </button>
                                  </Badge>
                                ))}
                              </div>
                            )}
                          </FormItem>

                          <div className="grid grid-cols-2 gap-3">
                            <FormItem>
                              <FormLabel className="flex items-center gap-1.5 text-xs">
                                <Clock className="h-3.5 w-3.5" />
                                Từ mốc (tùy chọn)
                              </FormLabel>
                              <FormControl>
                                <Input
                                  value={mediaStartTime}
                                  onChange={(e) => setMediaStartTime(e.target.value)}
                                  placeholder="vd: 00:30 hoặc 30"
                                  className="font-mono text-xs h-8"
                                  disabled={isCloningMedia}
                                />
                              </FormControl>
                            </FormItem>
                            <FormItem>
                              <FormLabel className="flex items-center gap-1.5 text-xs">
                                <Clock className="h-3.5 w-3.5" />
                                Đến mốc (tùy chọn)
                              </FormLabel>
                              <FormControl>
                                <Input
                                  value={mediaEndTime}
                                  onChange={(e) => setMediaEndTime(e.target.value)}
                                  placeholder="vd: 00:42 hoặc 42"
                                  className="font-mono text-xs h-8"
                                  disabled={isCloningMedia}
                                />
                              </FormControl>
                            </FormItem>
                          </div>
                          <p className="text-[11px] text-muted-foreground -mt-2">
                            Để trống để máy tự chọn 10s sạch nhất. Nếu video có nhiều người nói hoặc nhạc intro, điền
                            đúng 8–15 giây có giọng bạn muốn lấy.
                          </p>

                          {clonedPreview && (
                            <div className="rounded-lg border border-emerald-500/40 bg-emerald-500/5 p-3 space-y-2.5">
                              <div className="flex items-center justify-between gap-2">
                                <div className="flex items-center gap-1.5 text-xs font-medium text-emerald-700 dark:text-emerald-400">
                                  <CheckCircle2 className="h-4 w-4 shrink-0" />
                                  <span>Mẫu RAW vừa cắt cho “{clonedPreview.profileName}”</span>
                                </div>
                                <Button
                                  type="button"
                                  size="sm"
                                  className="h-7 px-2.5 text-xs"
                                  onClick={() => {
                                    setClonedPreview(null);
                                    setMediaUrlsText('');
                                    setMediaStartTime('');
                                    setMediaEndTime('');
                                    setMediaFiles([]);
                                    setProfileFormDraft(null);
                                    form.reset();
                                    setOpen(false);
                                  }}
                                >
                                  Xong, dùng giọng này
                                </Button>
                              </div>
                              <audio
                                key={clonedPreview.ts}
                                controls
                                className="w-full h-9"
                                src={apiClient.getMimvoxReferenceAudioUrl(
                                  clonedPreview.voiceId,
                                  clonedPreview.ts,
                                )}
                              />
                              <div className="flex flex-wrap gap-2 text-[11px] text-muted-foreground">
                                {clonedPreview.startS !== undefined &&
                                  clonedPreview.endS !== undefined && (
                                    <span>
                                      Mốc: {clonedPreview.startS}s – {clonedPreview.endS}s
                                    </span>
                                  )}
                                {clonedPreview.durationS !== undefined && (
                                  <span>• Thời lượng: {clonedPreview.durationS}s</span>
                                )}
                                {clonedPreview.medianF0Hz !== undefined && (
                                  <span>• Cao độ F0: {clonedPreview.medianF0Hz} Hz</span>
                                )}
                                {clonedPreview.contrastDb !== undefined && (
                                  <span>• Độ sạch: {clonedPreview.contrastDb} dB</span>
                                )}
                              </div>
                              <p className="text-[11px] text-muted-foreground">
                                Nghe thấy đúng giọng chưa? Nếu bị dính người khác hoặc nhạc, chỉ cần đổi mốc{' '}
                                <strong>Từ mốc – Đến mốc</strong> rồi bấm <strong>Tạo hồ sơ</strong> lại để cắt đè
                                ngay.
                              </p>
                            </div>
                          )}

                          <div className="rounded-md border border-border bg-muted/40 p-3 text-xs text-muted-foreground space-y-1">
                            <div className="font-medium text-foreground">Tự động xử lý chuẩn phòng thu:</div>
                            <div>• Chỉ tải luồng âm thanh (tự cắt chính xác nếu nhập mốc thời gian).</div>
                            <div>• Không cần tự cắt clip hay gõ chữ mẫu — tự lọc mẫu RAW 10s + khóa âm sắc F0/LTAS.</div>
                          </div>
                        </div>
                      ) : voiceSource === 'design' ? (
                        <div className="space-y-4">
                          <FormDescription>{t('profileForm.design.hint')}</FormDescription>

                          <DesignStartingPointChips prompt={designPrompt} onPick={setDesignPrompt} />

                          <FormItem>
                            <FormLabel>{t('profileForm.fields.designPrompt')}</FormLabel>
                            <FormControl>
                              <Textarea
                                value={designPrompt}
                                onChange={(e) => setDesignPrompt(e.target.value)}
                                placeholder={t('profileForm.design.placeholder')}
                                maxLength={MAX_DESIGN_PROMPT_LENGTH}
                                rows={6}
                                className="resize-none"
                              />
                            </FormControl>
                            <div className="flex justify-between">
                              <p className="text-xs text-muted-foreground">
                                {t('profileForm.design.engineNote')}
                              </p>
                              <p className="text-xs text-muted-foreground tabular-nums">
                                {designPrompt.length}/{MAX_DESIGN_PROMPT_LENGTH}
                              </p>
                            </div>
                          </FormItem>

                          <DesignDetailsSummary prompt={designPrompt} />
                        </div>
                      ) : voiceSource === 'builtin' ? (
                        <div className="space-y-4">
                          <FormDescription>{t('profileForm.builtin.hint')}</FormDescription>

                          <FormItem>
                            <FormLabel>{t('profileForm.fields.engine')}</FormLabel>
                            <Select
                              value={selectedPresetEngine}
                              onValueChange={setSelectedPresetEngine}
                            >
                              <FormControl>
                                <SelectTrigger>
                                  <SelectValue />
                                </SelectTrigger>
                              </FormControl>
                              <SelectContent>
                                <SelectItem value="kokoro">Kokoro 82M</SelectItem>
                                <SelectItem value="qwen_custom_voice">Qwen CustomVoice</SelectItem>
                              </SelectContent>
                            </Select>
                          </FormItem>

                          {/* Voice picker */}
                          <FormItem>
                            <FormLabel>{t('profileForm.fields.voice')}</FormLabel>
                            <div className="grid grid-cols-2 gap-1.5 max-h-[340px] overflow-y-auto pr-1">
                              {presetVoices.map((voice: PresetVoice) => (
                                <button
                                  key={voice.voice_id}
                                  type="button"
                                  onClick={() => {
                                    setSelectedPresetVoiceId(voice.voice_id);
                                    // Auto-set language from voice
                                    if (voice.language) {
                                      form.setValue('language', voice.language as LanguageCode);
                                    }
                                  }}
                                  className={`text-left px-3 py-2 rounded-md border text-sm transition-colors ${
                                    selectedPresetVoiceId === voice.voice_id
                                      ? 'border-accent bg-accent/10 text-accent-foreground'
                                      : 'border-border hover:bg-muted'
                                  }`}
                                >
                                  <div className="font-medium">{voice.name}</div>
                                  <div className="flex gap-1.5 mt-0.5">
                                    <Badge variant="outline" className="text-[10px] h-4 px-1">
                                      {voice.gender}
                                    </Badge>
                                    <Badge variant="outline" className="text-[10px] h-4 px-1">
                                      {voice.language}
                                    </Badge>
                                  </div>
                                </button>
                              ))}
                            </div>
                          </FormItem>
                        </div>
                      ) : (
                        <>
                          <Tabs
                            className="pt-0"
                            value={sampleMode}
                            onValueChange={(v) => {
                              const newMode = v as 'upload' | 'record' | 'system';
                              // Cancel any active recordings when switching modes
                              if (isRecording && newMode !== 'record') {
                                cancelRecording();
                              }
                              if (isSystemRecording && newMode !== 'system') {
                                cancelSystemRecording();
                              }
                              setSampleMode(newMode);
                            }}
                          >
                            <TabsList
                              className={`grid w-full ${platform.metadata.isTauri && isSystemAudioSupported ? 'grid-cols-3' : 'grid-cols-2'}`}
                            >
                              <TabsTrigger value="upload" className="flex items-center gap-2">
                                <Upload className="h-4 w-4 shrink-0" />
                                {t('profileForm.sampleTabs.upload')}
                              </TabsTrigger>
                              <TabsTrigger value="record" className="flex items-center gap-2">
                                <Mic className="h-4 w-4 shrink-0" />
                                {t('profileForm.sampleTabs.record')}
                              </TabsTrigger>
                              {platform.metadata.isTauri && isSystemAudioSupported && (
                                <TabsTrigger value="system" className="flex items-center gap-2">
                                  <Monitor className="h-4 w-4 shrink-0" />
                                  {t('profileForm.sampleTabs.system')}
                                </TabsTrigger>
                              )}
                            </TabsList>

                            <TabsContent value="upload" className="space-y-4">
                              <FormField
                                control={form.control}
                                name="sampleFile"
                                render={({ field: { onChange, name } }) => (
                                  <AudioSampleUpload
                                    file={selectedFile}
                                    onFileChange={onChange}
                                    onTranscribe={handleTranscribe}
                                    onPlayPause={handlePlayPause}
                                    isPlaying={isPlaying}
                                    isValidating={isValidatingAudio}
                                    isTranscribing={transcribe.isPending}
                                    isDisabled={
                                      audioDuration !== null &&
                                      isReferenceAudioTooLong(audioDuration)
                                    }
                                    fieldName={name}
                                  />
                                )}
                              />
                            </TabsContent>

                            <TabsContent value="record" className="space-y-4">
                              <FormField
                                control={form.control}
                                name="sampleFile"
                                render={() => (
                                  <AudioSampleRecording
                                    file={selectedFile}
                                    isRecording={isRecording}
                                    duration={duration}
                                    onStart={startRecording}
                                    onStop={stopRecording}
                                    onCancel={handleCancelRecording}
                                    onTranscribe={handleTranscribe}
                                    onPlayPause={handlePlayPause}
                                    isPlaying={isPlaying}
                                    isTranscribing={transcribe.isPending}
                                  />
                                )}
                              />
                            </TabsContent>

                            {platform.metadata.isTauri && isSystemAudioSupported && (
                              <TabsContent value="system" className="space-y-4">
                                <FormField
                                  control={form.control}
                                  name="sampleFile"
                                  render={() => (
                                    <AudioSampleSystem
                                      file={selectedFile}
                                      isRecording={isSystemRecording}
                                      duration={systemDuration}
                                      onStart={startSystemRecording}
                                      onStop={stopSystemRecording}
                                      onCancel={handleCancelRecording}
                                      onTranscribe={handleTranscribe}
                                      onPlayPause={handlePlayPause}
                                      isPlaying={isPlaying}
                                      isTranscribing={transcribe.isPending}
                                    />
                                  )}
                                />
                              </TabsContent>
                            )}
                          </Tabs>

                          <FormField
                            control={form.control}
                            name="referenceText"
                            render={({ field }) => (
                              <FormItem>
                                <FormLabel>{t('profileForm.fields.referenceText')}</FormLabel>
                                <FormControl>
                                  <Textarea
                                    placeholder={t('profileForm.fields.referenceTextPlaceholder')}
                                    className="min-h-[100px]"
                                    {...field}
                                  />
                                </FormControl>
                                <FormMessage />
                              </FormItem>
                            )}
                          />
                        </>
                      )}
                    </>
                  ) : (
                    // Editing mode
                    editingProfileId &&
                    editingProfile &&
                    (editingProfile.voice_type === 'preset' ? (
                      <div className="space-y-4 pt-4">
                        <div className="rounded-lg border border-border p-4 space-y-3">
                          <div className="text-sm font-medium text-muted-foreground">
                            {t('profileForm.builtin.badge')}
                          </div>
                          <div className="flex items-center gap-3">
                            <div className="text-lg font-semibold">
                              {presetVoices.find(
                                (v: PresetVoice) => v.voice_id === editingProfile.preset_voice_id,
                              )?.name ?? editingProfile.preset_voice_id}
                            </div>
                            <Badge variant="secondary" className="text-xs">
                              {editingProfile.preset_engine}
                            </Badge>
                          </div>
                          {(() => {
                            const voice = presetVoices.find(
                              (v: PresetVoice) => v.voice_id === editingProfile.preset_voice_id,
                            );
                            return voice ? (
                              <div className="flex gap-1.5">
                                <Badge variant="outline" className="text-xs">
                                  {voice.gender}
                                </Badge>
                                <Badge variant="outline" className="text-xs">
                                  {voice.language}
                                </Badge>
                              </div>
                            ) : null;
                          })()}
                        </div>
                        <p className="text-xs text-muted-foreground">
                          {t('profileForm.builtin.note')}
                        </p>

                        {editingMimvoxVoiceId && (
                          <div className="rounded-lg border border-border p-4 space-y-3">
                            <div className="flex items-center gap-2 text-sm font-medium">
                              <Volume2 className="h-4 w-4" />
                              <span>Mẫu giọng RAW đang dùng</span>
                            </div>
                            {mimvoxRefInfo?.has_reference ? (
                              <>
                                <audio
                                  key={`${editingMimvoxVoiceId}-${editRefVersion}`}
                                  controls
                                  className="w-full h-9"
                                  src={apiClient.getMimvoxReferenceAudioUrl(
                                    editingMimvoxVoiceId,
                                    editRefVersion,
                                  )}
                                />
                                <div className="flex flex-wrap gap-2 text-xs text-muted-foreground">
                                  {mimvoxRefInfo.duration_s !== undefined && (
                                    <Badge variant="outline" className="text-[11px]">
                                      {mimvoxRefInfo.duration_s}s
                                    </Badge>
                                  )}
                                  {mimvoxRefInfo.median_f0_hz && (
                                    <Badge variant="outline" className="text-[11px]">
                                      F0: {mimvoxRefInfo.median_f0_hz} Hz
                                    </Badge>
                                  )}
                                  {mimvoxRefInfo.contrast_db !== undefined && (
                                    <Badge variant="outline" className="text-[11px]">
                                      SNR: {mimvoxRefInfo.contrast_db} dB
                                    </Badge>
                                  )}
                                </div>
                                {mimvoxRefInfo.transcript && (
                                  <p className="text-xs text-muted-foreground italic bg-muted/40 rounded p-2">
                                    “{mimvoxRefInfo.transcript}”
                                  </p>
                                )}
                              </>
                            ) : (
                              <p className="text-xs text-muted-foreground">
                                Chưa có file mẫu RAW cho giọng này.
                              </p>
                            )}

                            <div className="pt-2 border-t space-y-2">
                              <div className="text-xs font-medium">
                                Đổi / cắt lại mẫu từ Link hoặc File
                              </div>
                              <Textarea
                                value={mediaUrlsText}
                                onChange={(e) => setMediaUrlsText(e.target.value)}
                                placeholder="Dán link YouTube / TikTok / Facebook…"
                                rows={2}
                                className="font-mono text-xs resize-none"
                                disabled={isCloningMedia}
                              />
                              <div className="grid grid-cols-2 gap-2">
                                <Input
                                  value={mediaStartTime}
                                  onChange={(e) => setMediaStartTime(e.target.value)}
                                  placeholder="Từ mốc (vd: 00:30)"
                                  className="font-mono text-xs h-8"
                                  disabled={isCloningMedia}
                                />
                                <Input
                                  value={mediaEndTime}
                                  onChange={(e) => setMediaEndTime(e.target.value)}
                                  placeholder="Đến mốc (vd: 00:42)"
                                  className="font-mono text-xs h-8"
                                  disabled={isCloningMedia}
                                />
                              </div>
                              <div className="flex items-center justify-between gap-2">
                                <Button
                                  type="button"
                                  variant="outline"
                                  size="sm"
                                  disabled={isCloningMedia}
                                  onClick={() => mediaFileInputRef.current?.click()}
                                >
                                  <Upload className="h-3.5 w-3.5 mr-1.5" />
                                  {mediaFiles.length > 0
                                    ? `Đã chọn ${mediaFiles.length} file`
                                    : 'Chọn file (tùy chọn)'}
                                </Button>
                                <Button
                                  type="button"
                                  size="sm"
                                  disabled={
                                    isCloningMedia ||
                                    (!mediaUrlsText.trim() && mediaFiles.length === 0)
                                  }
                                  onClick={async () => {
                                    setIsCloningMedia(true);
                                    try {
                                      const voiceName = editingProfile.name.replace(/\s*\(Mimvox\)\s*$/i, '').trim() || editingProfile.name;
                                      const res = await apiClient.cloneMimvoxFromMedia({
                                        name: voiceName,
                                        language: form.getValues('language') || editingProfile.language || 'vi',
                                        urls: mediaUrlsText.trim(),
                                        startTime: mediaStartTime,
                                        endTime: mediaEndTime,
                                        files: mediaFiles,
                                      });
                                      setEditRefVersion(Date.now());
                                      await refetchMimvoxRefInfo();
                                      await queryClient.invalidateQueries({ queryKey: ['profiles'] });
                                      toast({
                                        title: 'Đã cập nhật mẫu giọng RAW',
                                        description: `Mẫu mới: ${res.raw_reference?.duration_s ?? '?'}s, F0 ${res.raw_reference?.median_f0_hz ?? '?'} Hz. Bấm phát bên trên để nghe thử.`,
                                      });
                                    } catch (err) {
                                      toast({
                                        title: 'Cập nhật mẫu thất bại',
                                        description: err instanceof Error ? err.message : 'Lỗi không xác định',
                                        variant: 'destructive',
                                      });
                                    } finally {
                                      setIsCloningMedia(false);
                                    }
                                  }}
                                >
                                  {isCloningMedia ? (
                                    <>
                                      <Loader2 className="mr-1.5 h-3.5 w-3.5 animate-spin" />
                                      Đang cắt mẫu…
                                    </>
                                  ) : (
                                    'Cập nhật mẫu RAW'
                                  )}
                                </Button>
                              </div>
                              <input
                                ref={mediaFileInputRef}
                                type="file"
                                accept="video/*,audio/*,.mp4,.mov,.mkv,.webm,.m4a,.mp3,.wav,.flac"
                                multiple
                                className="hidden"
                                onChange={(e) => {
                                  const picked = Array.from(e.target.files ?? []);
                                  if (picked.length > 0) {
                                    setMediaFiles(picked.slice(0, 10));
                                  }
                                  e.target.value = '';
                                }}
                              />
                            </div>
                          </div>
                        )}
                      </div>
                    ) : editingProfile.voice_type === 'designed' ? (
                      <div className="space-y-4 pt-4">
                        <div className="rounded-lg border border-border p-4 space-y-3">
                          <div className="text-sm font-medium text-muted-foreground">
                            {t('profileForm.design.badge')}
                          </div>
                          <Textarea
                            value={designPrompt}
                            onChange={(e) => setDesignPrompt(e.target.value)}
                            placeholder={t('profileForm.design.placeholder')}
                            maxLength={MAX_DESIGN_PROMPT_LENGTH}
                            rows={6}
                            className="resize-none"
                          />
                          <p className="text-xs text-muted-foreground tabular-nums text-right">
                            {designPrompt.length}/{MAX_DESIGN_PROMPT_LENGTH}
                          </p>
                          <DesignDetailsSummary prompt={designPrompt} />
                          <Badge variant="secondary" className="text-xs">
                            {editingProfile.default_engine}
                          </Badge>
                        </div>
                        <p className="text-xs text-muted-foreground">
                          {t('profileForm.design.note')}
                        </p>
                      </div>
                    ) : (
                      <div>
                        <SampleList profileId={editingProfileId} />
                      </div>
                    ))
                  )}
                </div>

                {/* Right column: Profile info */}
                <div className="space-y-4 overflow-y-auto min-h-0">
                  {/* Avatar Upload */}
                  <FormField
                    control={form.control}
                    name="avatarFile"
                    render={() => (
                      <FormItem>
                        <FormControl>
                          <div className="flex justify-center pt-4 pb-2">
                            <div className="relative group">
                              <div className="h-24 w-24 rounded-full bg-muted flex items-center justify-center shrink-0 overflow-hidden border-2 border-border">
                                {avatarPreview ? (
                                  <img
                                    src={avatarPreview}
                                    alt={t('profileForm.avatar.alt')}
                                    className="h-full w-full object-cover"
                                  />
                                ) : (
                                  <Mic className="h-10 w-10 text-muted-foreground" />
                                )}
                              </div>
                              <button
                                type="button"
                                onClick={() => avatarInputRef.current?.click()}
                                className="absolute inset-0 rounded-full bg-accent/60 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center cursor-pointer"
                              >
                                <Edit2 className="h-6 w-6 text-accent-foreground" />
                              </button>
                              {(avatarPreview || editingProfile?.avatar_path) && (
                                <button
                                  type="button"
                                  onClick={handleRemoveAvatar}
                                  disabled={deleteAvatar.isPending}
                                  className="absolute bottom-0 right-0 h-6 w-6 rounded-full bg-background/60 backdrop-blur-sm text-muted-foreground flex items-center justify-center hover:bg-background/80 hover:text-foreground transition-colors shadow-sm border border-border/50"
                                >
                                  <X className="h-3.5 w-3.5" />
                                </button>
                              )}
                            </div>
                            <input
                              ref={avatarInputRef}
                              type="file"
                              accept="image/png,image/jpeg,image/webp"
                              onChange={handleAvatarFileChange}
                              className="hidden"
                            />
                          </div>
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <FormField
                    control={form.control}
                    name="name"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>{t('profileForm.fields.name')}</FormLabel>
                        <FormControl>
                          <Input placeholder={t('profileForm.fields.namePlaceholder')} {...field} />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <FormField
                    control={form.control}
                    name="description"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>{t('profileForm.fields.descriptionLabel')}</FormLabel>
                        <FormControl>
                          <Textarea
                            placeholder={t('profileForm.fields.descriptionPlaceholder')}
                            {...field}
                          />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <FormField
                    control={form.control}
                    name="personality"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>{t('profileForm.fields.personalityLabel')}</FormLabel>
                        <FormControl>
                          <Textarea
                            placeholder={t('profileForm.fields.personalityPlaceholder')}
                            className="min-h-[96px]"
                            {...field}
                          />
                        </FormControl>
                        <FormDescription>
                          {t('profileForm.fields.personalityHint')}
                        </FormDescription>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <FormField
                    control={form.control}
                    name="language"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>{t('profileForm.fields.language')}</FormLabel>
                        <Select onValueChange={field.onChange} defaultValue={field.value}>
                          <FormControl>
                            <SelectTrigger>
                              <SelectValue />
                            </SelectTrigger>
                          </FormControl>
                          <SelectContent>
                            {LANGUAGE_OPTIONS.map((lang) => (
                              <SelectItem key={lang.value} value={lang.value}>
                                {lang.label}
                              </SelectItem>
                            ))}
                          </SelectContent>
                        </Select>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <FormItem>
                    <FormLabel>{t('profileForm.fields.defaultEngine')}</FormLabel>
                    <Select
                      value={voiceSource === 'media_url' ? 'mimvox' : defaultEngine || '_none'}
                      onValueChange={(v) => {
                        const nextEngine = v === '_none' ? '' : v;
                        setDefaultEngine(nextEngine);
                        const variants = nextEngine ? ENGINE_MODEL_VARIANTS[nextEngine] : undefined;
                        if (!variants) {
                          setDefaultModelSize('');
                        } else {
                          const downloaded = variants.find((opt) =>
                            isVariantDownloaded(nextEngine, opt.value),
                          );
                          setDefaultModelSize(downloaded?.value ?? '');
                        }
                      }}
                      disabled={
                        voiceSource === 'builtin' ||
                        voiceSource === 'design' ||
                        voiceSource === 'media_url' ||
                        editingProfile?.voice_type === 'preset' ||
                        editingProfile?.voice_type === 'designed'
                      }
                    >
                      <FormControl>
                        <SelectTrigger>
                          <SelectValue placeholder={t('profileForm.fields.noPreference')} />
                        </SelectTrigger>
                      </FormControl>
                      <SelectContent>
                        <SelectItem value="_none">
                          {t('profileForm.fields.noPreference')}
                        </SelectItem>
                        {availableDefaultEngines.map((option) => {
                          const unavailableReason = unavailableEngines.get(option.value);
                          return (
                            <SelectItem
                              key={option.value}
                              value={option.value}
                              disabled={unavailableReason !== undefined}
                            >
                              {option.label}
                              {unavailableReason && (
                                <span className="block text-xs text-muted-foreground">
                                  {unavailableReason}
                                </span>
                              )}
                            </SelectItem>
                          );
                        })}
                      </SelectContent>
                    </Select>
                    <p className="text-xs text-muted-foreground">
                      {t('profileForm.fields.defaultEngineHint')}
                    </p>
                  </FormItem>

                  {activeVariants && (
                    <FormItem>
                      <FormLabel>{t('profileForm.fields.defaultModelSize')}</FormLabel>
                      <Select
                        value={defaultModelSize || '_none'}
                        onValueChange={(v) => {
                          setDefaultModelSize(v === '_none' ? '' : v);
                        }}
                        disabled={
                          voiceSource === 'builtin' ||
                          voiceSource === 'design' ||
                          editingProfile?.voice_type === 'preset' ||
                          editingProfile?.voice_type === 'designed'
                        }
                      >
                        <FormControl>
                          <SelectTrigger>
                            <SelectValue placeholder={t('profileForm.fields.noPreference')} />
                          </SelectTrigger>
                        </FormControl>
                        <SelectContent>
                          <SelectItem value="_none">
                            {t('profileForm.fields.noPreference')}
                          </SelectItem>
                          {activeVariants.map((variant) => {
                            const isDownloaded = isVariantDownloaded(defaultEngine, variant.value);
                            const statusLabel =
                              isDownloaded === undefined
                                ? ''
                                : isDownloaded
                                  ? ` (${t('profileForm.fields.modelDownloaded')})`
                                  : ` (${t('profileForm.fields.modelNotDownloaded')})`;
                            return (
                              <SelectItem key={variant.value} value={variant.value}>
                                {variant.label}
                                {statusLabel}
                              </SelectItem>
                            );
                          })}
                        </SelectContent>
                      </Select>
                      <p className="text-xs text-muted-foreground">
                        {t('profileForm.fields.defaultModelSizeHint')}
                      </p>
                    </FormItem>
                  )}

                  {editingProfileId && (
                    <div className="space-y-2">
                      <FormLabel>{t('profileForm.fields.defaultEffects')}</FormLabel>
                      <p className="text-xs text-muted-foreground">
                        {t('profileForm.fields.defaultEffectsHint')}
                      </p>
                      <EffectsChainEditor
                        value={profileEffectsChain}
                        onChange={(chain) => {
                          setProfileEffectsChain(chain);
                          setEffectsDirty(true);
                        }}
                        compact
                      />
                    </div>
                  )}
                </div>
              </div>

              <div className="flex gap-2 justify-end mt-6 pt-4 border-t">
                <Button type="button" variant="outline" onClick={() => handleOpenChange(false)}>
                  {t('common.cancel')}
                </Button>
                <Button
                  type="submit"
                  disabled={
                    createProfile.isPending ||
                    updateProfile.isPending ||
                    addSample.isPending ||
                    isCloningMedia
                  }
                >
                  {isCloningMedia ? (
                    <>
                      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                      Đang tải &amp; lọc giọng…
                    </>
                  ) : createProfile.isPending || updateProfile.isPending || addSample.isPending ? (
                    t('profileForm.actions.saving')
                  ) : editingProfileId ? (
                    t('profileForm.actions.saveChanges')
                  ) : (
                    t('profileForm.actions.createProfile')
                  )}
                </Button>
              </div>
            </form>
          </Form>
        </div>
      </DialogContent>
    </Dialog>
  );
}
