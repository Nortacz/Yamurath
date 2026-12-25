#include "World/MetinAnim.h"
#include "Animation/AnimInstanceProxy.h"
#include "Animation/AnimMontage.h"
#include "Animation/AnimSequence.h"
#include "AnimationRuntime.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"

const FName UMetinAnim::Slot("DefaultSlot");

namespace
{
	enum { Idle, Walk, Run, RunLeft, RunRight, Air, Settle, MoveCount };

	/** Prvni snimky odrazu jsou podrep jeste na zemi, postava uz ale leti */
	constexpr float TakeOffSkip = 0.15f;

	struct FMetinAnimProxy : public FAnimInstanceProxy
	{
		const UAnimSequence* Sequences[MoveCount] = {};
		float Weights[MoveCount] = { 1.0f };
		double Times[MoveCount] = {};
		float SlotWeight = 0.0f;
		float SourceWeight = 1.0f;
		float TotalWeight = 1.0f;

		/** Spolecny rytmus kroku 0 az 1, chuze a beh hrdiny slapou podle nej */
		double Phase = 0.0;
		float Lean = 0.0f;
		float LastYaw = 0.0f;
		float AirTime = 0.0f;
		bool bTookOff = false;
		bool bRunning = false;
		bool bWasGoing = false;
		bool bWasAir = false;

		explicit FMetinAnimProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

		virtual void Initialize(UAnimInstance* Instance) override
		{
			FAnimInstanceProxy::Initialize(Instance);
			RegisterSlotNodeWithAnimInstance(UMetinAnim::Slot);

			// at cela smecka nedycha stejne
			Times[Idle] = FMath::FRandRange(0.0f, 3.0f);
		}

		static double Length(const UAnimSequence* Sequence)
		{
			return Sequence ? Sequence->GetPlayLength() : 0.0;
		}

		/** Bezi na hernim vlakne: precte pohyb postavy a posune animace */
		virtual void PreUpdate(UAnimInstance* Instance, float DeltaSeconds) override
		{
			FAnimInstanceProxy::PreUpdate(Instance, DeltaSeconds);

			const AActor* Owner = Instance->GetOwningActor();
			if (!Owner)
			{
				return;
			}

			const FMoveSet& Moves = CastChecked<UMetinAnim>(Instance)->Moves;
			const ACharacter* Character = Cast<ACharacter>(Owner);
			const FVector Velocity = Owner->GetVelocity();
			// jen pohyb dopredu: koho uder odhodi dozadu, ten neutika pozpatku
			const float Speed = FMath::Max(0.0f, static_cast<float>(Velocity | Owner->GetActorForwardVector())) / FMath::Max(0.1f, Owner->GetActorScale3D().X);
			const bool bFalling = Character && Character->GetCharacterMovement()->IsFalling();
			const bool bGoing = Character && !Character->GetCharacterMovement()->GetCurrentAcceleration().IsNearlyZero();

			Sequences[Idle] = Moves.Idle;
			Sequences[Walk] = Moves.Walk;
			Sequences[Run] = Moves.Run;
			Sequences[RunLeft] = Moves.RunLeft;
			Sequences[RunRight] = Moves.RunRight;

			// schod nebo hrbolek jeste neni skok
			AirTime = bFalling ? AirTime + DeltaSeconds : 0.0f;
			const bool bAir = Moves.Air && bFalling && (AirTime > 0.12f || Velocity.Z > 150.0);
			if (bAir)
			{
				if (!bWasAir)
				{
					bTookOff = Velocity.Z > 150.0;
					AirTime = 0.0f;
				}
				PickAir(Moves);
			}

			// jednou za zastaveni nebo dopad na miste
			if (!bGoing && !bFalling && ((bWasGoing && Moves.Stop && Speed > Moves.RunSpeed * 0.6f) || (bWasAir && Moves.Land)))
			{
				Sequences[Settle] = bWasAir ? Moves.Land : Moves.Stop;
				Times[Settle] = 0.0;
			}
			const bool bSettle = Sequences[Settle] && !bGoing && !bAir && Times[Settle] < Length(Sequences[Settle]) - 0.25;
			Times[Settle] = FMath::Min(Times[Settle] + DeltaSeconds * 1.25, FMath::Max(0.0, Length(Sequences[Settle]) - 0.001));
			bWasGoing = bGoing;
			bWasAir = bAir;

			// krok a cval zvirete se prolnout nedaji, nohy by se krizily; klus a beh hrdiny ano
			const bool bMix = Moves.Walk && Moves.RunSpeed < Moves.WalkSpeed * 2.5f;
			bRunning = Speed > FMath::Sqrt(Moves.WalkSpeed * Moves.RunSpeed) * (bRunning ? 0.8f : 1.0f);
			const float RunPart = !Moves.Walk ? 1.0f : bMix ? FMath::Clamp((Speed - Moves.WalkSpeed) / FMath::Max(1.0f, Moves.RunSpeed - Moves.WalkSpeed), 0.0f, 1.0f) : (bRunning ? 1.0f : 0.0f);
			const float Going = bAir || bSettle ? 0.0f : FMath::Clamp(Speed / 40.0f, 0.0f, 1.0f);

			const float Yaw = Owner->GetActorRotation().Yaw;
			const float Turn = Moves.RunLeft && Moves.RunRight && DeltaSeconds > 0.0f ? FMath::FindDeltaAngleDegrees(LastYaw, Yaw) / DeltaSeconds / 300.0f : 0.0f;
			LastYaw = Yaw;
			Lean = FMath::FInterpTo(Lean, FMath::Clamp(Turn, -1.0f, 1.0f), DeltaSeconds, 7.0f);

			float Target[MoveCount] = {};
			Target[Idle] = bAir || bSettle ? 0.0f : 1.0f - Going;
			Target[Walk] = Going * (1.0f - RunPart);
			Target[Run] = Going * RunPart * (1.0f - FMath::Abs(Lean));
			Target[RunLeft] = Going * RunPart * FMath::Max(0.0f, -Lean);
			Target[RunRight] = Going * RunPart * FMath::Max(0.0f, Lean);
			Target[Air] = bAir ? 1.0f : 0.0f;
			Target[Settle] = bSettle ? 1.0f : 0.0f;

			for (int32 Index = 0; Index < MoveCount; ++Index)
			{
				Weights[Index] = Sequences[Index] ? FMath::FInterpConstantTo(Weights[Index], Target[Index], DeltaSeconds, bAir ? 12.0f : 6.0f) : 0.0f;
			}

			Advance(Idle, DeltaSeconds);
			if (bMix)
			{
				// delka kroku se meni s rychlosti, takze nohy neklouzou ani mezi klusem a behem
				const double Beat = FMath::Lerp(Length(Moves.Walk), Length(Moves.Run), RunPart);
				const double Stride = FMath::Lerp(Moves.WalkSpeed * Length(Moves.Walk), Moves.RunSpeed * Length(Moves.Run), RunPart);
				Phase = FMath::Frac(Phase + DeltaSeconds * FMath::Clamp(Speed / FMath::Max(1.0, Stride), 0.5 / Beat, 1.6 / Beat));
				for (const int32 Index : { Walk, Run, RunLeft, RunRight })
				{
					Times[Index] = Phase * Length(Sequences[Index]);
				}
			}
			else
			{
				Advance(Walk, DeltaSeconds * FMath::Clamp(Speed / Moves.WalkSpeed, 0.5f, 1.6f));
				Advance(Run, DeltaSeconds * FMath::Clamp(Speed / Moves.RunSpeed, 0.5f, 1.6f));
			}
		}

		void Advance(int32 Index, float Step)
		{
			const double Total = Length(Sequences[Index]);
			Times[Index] = Total > 0.0 ? FMath::Fmod(Times[Index] + Step, Total) : 0.0;
		}

		/** Po odrazu jdou snimky skoku za sebou, pak se opakuje let */
		void PickAir(const FMoveSet& Moves)
		{
			double Left = AirTime + (bTookOff ? TakeOffSkip : 0.0f);
			if (bTookOff)
			{
				for (const UAnimSequence* Part : Moves.TakeOff)
				{
					if (Left < Length(Part))
					{
						Sequences[Air] = Part;
						Times[Air] = Left;
						return;
					}
					Left -= Length(Part);
				}
			}
			Sequences[Air] = Moves.Air;
			Times[Air] = FMath::Fmod(Left, FMath::Max(0.01, Length(Moves.Air)));
		}

		virtual void Update(float DeltaSeconds) override
		{
			GetSlotWeight(UMetinAnim::Slot, SlotWeight, SourceWeight, TotalWeight);
			UpdateSlotNodeWeight(UMetinAnim::Slot, SlotWeight, 1.0f);
		}

		virtual bool Evaluate(FPoseContext& Output) override
		{
			FPoseContext Source(Output);
			Source.ResetToRefPose();
			float Total = 0.0f;

			for (int32 Index = 0; Index < MoveCount; ++Index)
			{
				if (Weights[Index] > 0.01f && Sequences[Index] && Sequences[Index]->GetSkeleton())
				{
					FPoseContext One(Output);
					FAnimationPoseData OneData(One);
					Sequences[Index]->GetAnimationPose(OneData, FAnimExtractContext(Times[Index], false));

					if (Total > 0.0f)
					{
						FAnimationPoseData SourceData(Source);
						FAnimationRuntime::BlendTwoPosesTogetherInPlace(SourceData, OneData, Total / (Total + Weights[Index]));
					}
					else
					{
						Source = One;
					}
					Total += Weights[Index];
				}
			}

			// pri vymene zbroje uprostred seku uz montaz nebezi, vaha z minuleho snimku ale zustala
			if (SlotWeight <= ZERO_ANIMWEIGHT_THRESH || GetMontageEvaluationData().IsEmpty())
			{
				Output = Source;
			}
			else
			{
				FAnimationPoseData OutputData(Output);
				SlotEvaluatePose(UMetinAnim::Slot, FAnimationPoseData(Source), SourceWeight, OutputData, SlotWeight, TotalWeight);
			}
			return true;
		}
	};
}

FAnimInstanceProxy* UMetinAnim::CreateAnimInstanceProxy()
{
	return new FMetinAnimProxy(this);
}

UMetinAnim* UMetinAnim::Setup(USkeletalMeshComponent* Mesh, const FMoveSet& NewMoves)
{
	Mesh->SetAnimInstanceClass(StaticClass());
	UMetinAnim* Anim = Cast<UMetinAnim>(Mesh->GetAnimInstance());

	if (Anim)
	{
		Anim->Moves = NewMoves;
	}
	return Anim;
}

UAnimMontage* UMetinAnim::PlayAction(UAnimSequence* Action, float Rate, bool bStay)
{
	UAnimMontage* Montage = Action ? PlaySlotAnimationAsDynamicMontage(Action, Slot, 0.1f, 0.2f, Rate) : nullptr;

	// az na bezici kopii: ta si nastaveni montaze opsala uz pri spusteni, zmena v montazi by mrtve zase postavila
	if (FAnimMontageInstance* Playing = bStay ? GetActiveInstanceForMontage(Montage) : nullptr)
	{
		Playing->bEnableAutoBlendOut = false;
	}
	return Montage;
}
