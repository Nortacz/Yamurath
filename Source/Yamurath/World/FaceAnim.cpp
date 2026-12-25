#include "World/FaceAnim.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstanceProxy.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"

namespace
{
	enum class EDrive : uint8 { Mouth, Blink, LookSide, LookUp, Jaw, Cheeks, Brow, Eyes, Smile, Build, Count };

	/** Co ktera kost obliceje dela, kdyz je jeji pohyb nebo rys na 1 */
	struct FFacePart
	{
		const TCHAR* Bone;
		EDrive Drive;

		/** Stupne: pohled do strany kolem svisle osy, vsechno ostatni nahoru a dolu */
		float Turn = 0.0f;

		/** Posun v cm: X k leve ruce, Y dopredu, Z nahoru */
		FVector Shift = FVector::ZeroVector;

		/** Zvetseni i s tim, co na kosti visi */
		float Grow = 0.0f;
	};

	// kosti maji stejna jmena u vsech postav z Paragonu
	const FFacePart FaceParts[] =
	{
		{ TEXT("neck_01"), EDrive::LookSide, 0.35f },
		{ TEXT("head"), EDrive::LookSide, 0.65f },
		{ TEXT("head"), EDrive::LookUp, 1.0f },

		{ TEXT("C_jaw"), EDrive::Mouth, -11.0f },
		{ TEXT("L_brow_mid"), EDrive::Mouth, 0.0f, FVector(0.0, 0.0, 0.22) },
		{ TEXT("R_brow_mid"), EDrive::Mouth, 0.0f, FVector(0.0, 0.0, 0.22) },
		// vicko lezi na povrchu oka, proto se krome otoceni i posune dolu
		{ TEXT("L_eye_lid_upper_mid"), EDrive::Blink, -28.0f, FVector(0.0, 0.0, -0.8) },
		{ TEXT("R_eye_lid_upper_mid"), EDrive::Blink, -28.0f, FVector(0.0, 0.0, -0.8) },

		{ TEXT("C_jaw"), EDrive::Jaw, 0.0f, FVector::ZeroVector, 0.1f },
		{ TEXT("L_cheek_inner"), EDrive::Cheeks, 0.0f, FVector(0.6, 0.35, 0.0) },
		{ TEXT("R_cheek_inner"), EDrive::Cheeks, 0.0f, FVector(-0.6, 0.35, 0.0) },
		{ TEXT("C_brow_mid"), EDrive::Brow, 0.0f, FVector(0.0, 0.0, 0.5) },
		{ TEXT("L_brow_mid"), EDrive::Brow, 0.0f, FVector(0.0, 0.0, 0.5) },
		{ TEXT("R_brow_mid"), EDrive::Brow, 0.0f, FVector(0.0, 0.0, 0.5) },
		{ TEXT("L_brow_outer"), EDrive::Brow, 0.0f, FVector(0.0, 0.0, -0.2) },
		{ TEXT("R_brow_outer"), EDrive::Brow, 0.0f, FVector(0.0, 0.0, -0.2) },
		{ TEXT("L_eye_lid_upper_mid"), EDrive::Eyes, 0.0f, FVector(0.0, 0.0, -0.4) },
		{ TEXT("R_eye_lid_upper_mid"), EDrive::Eyes, 0.0f, FVector(0.0, 0.0, -0.4) },
		{ TEXT("L_eye_lid_lower_mid"), EDrive::Eyes, 0.0f, FVector(0.0, 0.0, 0.15) },
		{ TEXT("R_eye_lid_lower_mid"), EDrive::Eyes, 0.0f, FVector(0.0, 0.0, 0.15) },
		{ TEXT("L_lip_corner"), EDrive::Smile, 0.0f, FVector(0.35, -0.15, 0.5) },
		{ TEXT("R_lip_corner"), EDrive::Smile, 0.0f, FVector(-0.35, -0.15, 0.5) },

		// jen hlava: s krkem by se hnula i kuze ve vystrihu a vznikla by v ni skvira
		{ TEXT("head"), EDrive::Build, 0.0f, FVector(0.0, 0.0, -4.0), 0.14f },
		{ TEXT("upperarm_l"), EDrive::Build, 0.0f, FVector(-2.4, 0.0, -0.8) },
		{ TEXT("upperarm_r"), EDrive::Build, 0.0f, FVector(2.4, 0.0, -0.8) },
	};

	struct FFaceProxy : public FAnimSingleNodeInstanceProxy
	{
		struct FBone
		{
			int32 Index;
			const FFacePart* Part;

			/** Osa otaceni a posun v souradnicich rodicovske kosti */
			FVector Axis;
			FVector Shift;
		};
		TArray<FBone> Bones;
		float Amounts[static_cast<int32>(EDrive::Count)] = {};
		float BlinkTime = 0.0f;

		explicit FFaceProxy(UAnimInstance* Instance) : FAnimSingleNodeInstanceProxy(Instance) {}

		virtual void Initialize(UAnimInstance* Instance) override
		{
			FAnimSingleNodeInstanceProxy::Initialize(Instance);
			BlinkTime = FMath::FRandRange(0.5f, 4.0f);
			Bones.Reset();

			const USkeletalMesh* Model = Instance->GetSkelMeshComponent()->GetSkeletalMeshAsset();
			if (!Model)
			{
				return;
			}
			const FReferenceSkeleton& Bonework = Model->GetRefSkeleton();
			for (const FFacePart& Part : FaceParts)
			{
				const int32 Index = Bonework.FindBoneIndex(Part.Bone);
				if (Index == INDEX_NONE)
				{
					continue;
				}
				FQuat Parent = FQuat::Identity;
				for (int32 Up = Bonework.GetParentIndex(Index); Up != INDEX_NONE; Up = Bonework.GetParentIndex(Up))
				{
					Parent = Bonework.GetRefBonePose()[Up].GetRotation() * Parent;
				}
				const FVector Axis = Part.Drive == EDrive::LookSide ? FVector::ZAxisVector : FVector::XAxisVector;
				Bones.Add({ Index, &Part, Parent.UnrotateVector(Axis), Parent.UnrotateVector(Part.Shift) });
			}
		}

		virtual void PreUpdate(UAnimInstance* Instance, float DeltaSeconds) override
		{
			FAnimSingleNodeInstanceProxy::PreUpdate(Instance, DeltaSeconds);

			const UFaceAnim* Face = CastChecked<UFaceAnim>(Instance);
			// mrknuti trva 0.18 s
			BlinkTime -= DeltaSeconds;
			if (BlinkTime < -0.18f)
			{
				BlinkTime = FMath::FRandRange(1.8f, 5.5f);
			}
			// puvodni animace ma vicka napul zavrena a vsichni vypadali ospale, mezi mrknutimi je proto kousek nadzvednout
			constexpr float Open = -0.32f;
			const float Blink = BlinkTime < 0.0f ? FMath::Lerp(1.0f, Open, FMath::Abs(BlinkTime / 0.09f + 1.0f)) : Open;

			// ve stejnem poradi jako EDrive
			const FFaceShape& Shape = Face->Shape;
			const float Now[] = { Face->Mouth, Blink, Face->Look.X, Face->Look.Y, Shape.Jaw, Shape.Cheeks, Shape.Brow, Shape.Eyes, Shape.Smile, Shape.Build };
			static_assert(UE_ARRAY_COUNT(Now) == UE_ARRAY_COUNT(Amounts));
			FMemory::Memcpy(Amounts, Now, sizeof(Now));
		}

		virtual bool Evaluate(FPoseContext& Output) override
		{
			const bool bDone = FAnimSingleNodeInstanceProxy::Evaluate(Output);
			for (const FBone& Bone : Bones)
			{
				const FCompactPoseBoneIndex Index = Output.Pose.GetBoneContainer().MakeCompactPoseIndex(FMeshPoseBoneIndex(Bone.Index));
				if (Index == INDEX_NONE)
				{
					continue;
				}
				const float Amount = Amounts[static_cast<int32>(Bone.Part->Drive)];
				FTransform& Local = Output.Pose[Index];
				Local.SetRotation(FQuat(Bone.Axis, FMath::DegreesToRadians(Bone.Part->Turn * Amount)) * Local.GetRotation());
				Local.AddToTranslation(Bone.Shift * Amount);
				Local.SetScale3D(Local.GetScale3D() * (1.0f + Bone.Part->Grow * Amount));
			}
			return bDone;
		}
	};
}

FAnimInstanceProxy* UFaceAnim::CreateAnimInstanceProxy()
{
	return new FFaceProxy(this);
}

UFaceAnim* UFaceAnim::Play(USkeletalMeshComponent* Mesh, UAnimSequence* Idle)
{
	Mesh->SetAnimInstanceClass(StaticClass());
	UFaceAnim* Face = Cast<UFaceAnim>(Mesh->GetAnimInstance());
	if (Face)
	{
		Face->SetAnimationAsset(Idle, true);
		Face->SetPlaying(true);
	}
	return Face;
}
