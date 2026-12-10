"""Testable condition selection: remove video after keep=5; retain style only if supplied."""
def select_condition(i,base,full,keep=5):
    if not 0<=i<20:raise ValueError("step index")
    return full if i<keep else base
def make_conditions(runner,prompt,ref_video,latent,rows,geometry,style,concat,image_seed,style_instruction):
    if style:
        ref_image,image_latent=runner.image(style)
        image_rows=runner.reference_rows(image_latent,image_seed)
        prompt=prompt.rstrip()+"\n\nstyle_reference_guidance: "+style_instruction
        base=runner.condition(prompt,[ref_image],[image_latent],image_rows,geometry)
        full=runner.condition(prompt,[ref_image,ref_video],[image_latent,latent],concat([image_rows,rows]),geometry)
        assert base.rows.shape[0]>0 and full.rows.shape[0]-base.rows.shape[0]==rows.shape[0]
    else:
        base=runner.condition(prompt,[],[],rows[:0].clone(),geometry)
        full=runner.condition(prompt,[ref_video],[latent],rows,geometry)
        assert base.rows.shape[0]==0 and full.rows.shape[0]>0
    return base,full
